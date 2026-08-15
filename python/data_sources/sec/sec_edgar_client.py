"""
Real SEC EDGAR XBRL client.

Run this OUTSIDE the restricted chat sandbox -- on your own machine or
any environment with normal internet access. It needs nothing but the
standard library plus `requests`:

    pip install requests

No API key required. SEC's only requirement is a descriptive
User-Agent header identifying you, and a self-imposed rate limit of
<=10 requests/second (this client defaults to a safe ~5/sec).

Usage:
    from sec_edgar_client import SecEdgarClient
    client = SecEdgarClient(user_agent="Your Name your_email@example.com")
    facts = client.get_company_facts("AAPL")
    revenue_series = client.get_concept("AAPL", "RevenueFromContractWithCustomerExcludingAssessedTax")

--------------------------------------------------------------------
CHANGES vs the original version of this file, and why:

1. companyfacts is now fetched ONCE per ticker and cached, instead of
   one companyconcept API call per (field, tag-attempt, fiscal year).
   get_annual_statement() used to make ~20+ requests per company-year;
   pulling the full 16-company x 4-year universe would have taken
   hundreds of rate-limited requests. It now takes one request per
   company, total, regardless of how many years/fields you ask for.

2. Tag fallback now MERGES across candidate tags per fiscal year,
   instead of using whichever tag is tried first. A company can (and
   does) switch which XBRL tag it reports a concept under across its
   filing history -- e.g. NVIDIA tags Revenue under "Revenues" for
   some fiscal years and "RevenueFromContractWithCustomerExcluding
   AssessedTax" for others. The old per-year lookup already avoided
   the worst version of this bug (it re-tried tags per year), but
   it's now explicit and tested rather than incidental.

3. Added a duration check: SEC's form/fp/fy fields describe the FILING,
   not each individual fact inside it. A 10-K can embed unaudited
   quarterly figures (segment tables, "selected quarterly data"
   footnotes) under the exact same tag, and those still inherit
   form="10-K", fp="FY" from the parent filing even though their real
   date span is ~3 months. Confirmed this exact failure on Apple:
   without this check, Apple FY2018 Revenue came back as $62.9B (its
   Q4 FY2018 quarterly figure) instead of the true annual $265.6B.
   Now any fact whose (end - start) isn't 350-380 days is rejected.

4. total_equity now prefers the tag INCLUDING noncontrolling interest
   first, not last. The accounting identity Assets = Liabilities +
   Equity only holds with TOTAL equity. A company with a minority
   stake in a subsidiary/JV (Tesla, NVIDIA in some years) will
   systematically fail balance validation by a small, consistent
   percentage every year if parent-only equity is used instead.

5. Ticker->CIK resolution now falls back to SEC's live company_tickers
   .json lookup for any ticker not in the hardcoded map below, instead
   of raising KeyError. The hardcoded map stays as a fast path for the
   Version-1 16-company universe; you're no longer limited to it.
"""
import time
import json
from pathlib import Path
import requests

BASE = "https://data.sec.gov"
WWW_BASE = "https://www.sec.gov"

# CIKs for the FROS Version-1 universe. Kept as a fast path -- any
# ticker NOT in this map is resolved dynamically via SEC's ticker
# lookup file instead of failing (see _resolve_cik).
TICKER_TO_CIK = {
    "AAPL": "0000320193",
    "MSFT": "0000789019",
    "NVDA": "0001045810",
    "META": "0001326801",
    "AMZN": "0001018724",
    "JPM":  "0000019617",
    "GS":   "0000886982",
    "V":    "0001403161",
    "MA":   "0001141391",
    "PFE":  "0000078003",
    "JNJ":  "0000200406",
    "XOM":  "0000034088",
    "CVX":  "0000093410",
    "WMT":  "0000104169",
    "COST": "0000909832",
    "KO":   "0000021344",
}

# Priority-ordered tag fallbacks per schema field. Companies don't all
# use the same XBRL tag for the same concept. Every candidate tag is
# now checked and MERGED per fiscal year (see _merged_annual_series) --
# priority order still matters (earlier tag wins when both have data
# for the same year), but a year is only left blank if NONE of the
# candidates cover it.
TAG_FALLBACKS = {
    "revenue": [
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "RevenueFromContractWithCustomerIncludingAssessedTax",
        "Revenues",
        # Pre-2018 US GAAP taxonomy split goods vs services revenue
        # rather than one aggregate tag -- goods-sellers commonly used
        # ONLY this tag before adopting ASC 606 / the newer
        # "RevenueFromContractWithCustomer*" tags (confirmed on
        # Coca-Cola: Revenue was blank for 2009-2017 without this).
        "SalesRevenueNet",
        "SalesRevenueGoodsNet",
        "SalesRevenueServicesNet",
    ],
    "cost_of_revenue": [
        "CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold", "CostOfServices",
    ],
    "operating_income": ["OperatingIncomeLoss"],
    "interest_expense": [
        "InterestExpense", "InterestExpenseDebt", "InterestIncomeExpenseNet",
        "InterestIncomeExpenseNonoperatingNet", "InterestAndDebtExpense",
    ],
    "net_income": ["NetIncomeLoss", "ProfitLoss"],
    "eps_diluted": ["EarningsPerShareDiluted"],
    "shares_diluted": ["WeightedAverageNumberOfDilutedSharesOutstanding"],
    "cash_and_equivalents": ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"],
    "accounts_receivable": ["AccountsReceivableNetCurrent", "ReceivablesNetCurrent", "AccountsReceivableNet"],
    "inventory": ["InventoryNet"],
    "total_current_assets": ["AssetsCurrent"],
    "ppe_net": ["PropertyPlantAndEquipmentNet"],
    "total_assets": ["Assets"],
    "accounts_payable": ["AccountsPayableCurrent"],
    "total_current_liabilities": ["LiabilitiesCurrent"],
    "long_term_debt": ["LongTermDebtNoncurrent", "LongTermDebt"],
    "total_liabilities": ["Liabilities"],
    "total_equity": [
        # IMPORTANT: NCI-inclusive tag listed FIRST -- see change note #4 above.
        "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
        "StockholdersEquity",
    ],
    "operating_cash_flow": ["NetCashProvidedByUsedInOperatingActivities"],
    "capital_expenditure": [
        "PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsForCapitalImprovements",
        "PaymentsToAcquireProductiveAssets",
    ],
    "dividends_paid": ["PaymentsOfDividends", "PaymentsOfDividendsCommonStock"],
}


def _is_annual_duration(point: dict) -> bool:
    """
    Confirms a fact's ACTUAL date span is ~1 year, rather than trusting
    fp == "FY" alone. See change note #3 above. Instant facts (balance
    sheet items) have no "start" key -- always accepted, no duration to check.
    """
    start, end = point.get("start"), point.get("end")
    if start is None or end is None:
        return True
    try:
        from datetime import date
        span_days = (date.fromisoformat(end) - date.fromisoformat(start)).days
    except (TypeError, ValueError):
        return True
    return 350 <= span_days <= 380


class SecEdgarClient:
    def __init__(self, user_agent: str, requests_per_second: float = 5.0):
        if "@" not in user_agent:
            raise ValueError("SEC requires a real User-Agent, e.g. 'Your Name your_email@example.com'")
        self.headers = {"User-Agent": user_agent}
        self.min_interval = 1.0 / requests_per_second
        self._last_call = 0.0
        self._facts_cache = {}       # {cik: companyfacts json} -- one fetch per company, ever
        self._cik_lookup_cache = None  # SEC's full ticker->CIK table, fetched at most once

    def _get(self, url: str) -> dict:
        elapsed = time.time() - self._last_call
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        r = requests.get(url, headers=self.headers, timeout=30)
        self._last_call = time.time()
        if r.status_code == 404:
            return {}
        r.raise_for_status()
        return r.json()

    def _resolve_cik(self, ticker: str) -> str:
        if ticker in TICKER_TO_CIK:
            return TICKER_TO_CIK[ticker]
        # Fall back to SEC's live ticker->CIK table for anything outside
        # the hardcoded Version-1 universe, instead of raising KeyError.
        if self._cik_lookup_cache is None:
            self._cik_lookup_cache = self._get(f"{WWW_BASE}/files/company_tickers.json")
        for entry in self._cik_lookup_cache.values():
            if entry.get("ticker", "").upper() == ticker.upper():
                return str(entry["cik_str"]).zfill(10)
        raise KeyError(f"No CIK found for '{ticker}' (checked hardcoded map and SEC's live ticker file)")

    def _cik(self, ticker: str) -> str:
        return self._resolve_cik(ticker)

    def find_company(self, query: str) -> dict | None:
        """
        Resolve a free-text company name OR ticker to SEC's canonical
        ticker + title, using SEC's public company_tickers.json
        directory (the same source _resolve_cik falls back to for
        tickers outside the Version-1 hardcoded map).

        This is the public lookup entry point -- previously only the
        private ticker->CIK fallback existed, so anything wanting to
        resolve a company *name* (not already a known ticker) had no
        supported way in. python/lookup/company_lookup.py uses this.

        Returns {"ticker": ..., "name": ..., "cik": ...} or None if
        nothing matches.
        """
        if self._cik_lookup_cache is None:
            self._cik_lookup_cache = self._get(f"{WWW_BASE}/files/company_tickers.json")

        q_ticker = query.strip().upper()
        q_name = query.strip().lower()

        # 1. Exact ticker match.
        for entry in self._cik_lookup_cache.values():
            if entry.get("ticker", "").upper() == q_ticker:
                return {
                    "ticker": entry["ticker"].upper(),
                    "name": entry.get("title", entry["ticker"]),
                    "cik": str(entry["cik_str"]).zfill(10),
                }

        # 2. Exact company-name match.
        for entry in self._cik_lookup_cache.values():
            if entry.get("title", "").lower() == q_name:
                return {
                    "ticker": entry["ticker"].upper(),
                    "name": entry["title"],
                    "cik": str(entry["cik_str"]).zfill(10),
                }

        # 3. Substring match as a last resort (e.g. "apple" -> "Apple Inc.").
        #    Prefer the shortest matching title -- avoids "Apple Inc."
        #    losing to "Apple Hospitality REIT Inc." for a bare "apple" query.
        candidates = [
            entry for entry in self._cik_lookup_cache.values()
            if q_name in entry.get("title", "").lower()
        ]
        if candidates:
            best = min(candidates, key=lambda e: len(e.get("title", "")))
            return {
                "ticker": best["ticker"].upper(),
                "name": best["title"],
                "cik": str(best["cik_str"]).zfill(10),
            }

        return None

    def get_company_facts(self, ticker: str) -> dict:
        """Every XBRL fact the company has ever reported. Cached per ticker after the first call."""
        cik = self._cik(ticker)
        if cik not in self._facts_cache:
            self._facts_cache[cik] = self._get(f"{BASE}/api/xbrl/companyfacts/CIK{cik}.json")
        return self._facts_cache[cik]

    def get_concept(self, ticker: str, tag: str, taxonomy: str = "us-gaap") -> dict:
        """
        All historical values for a single XBRL tag, sliced out of the
        cached companyfacts payload (no separate network call needed --
        kept as a public method for compatibility/debugging, but
        get_annual_value/get_annual_statement no longer use it directly).
        """
        facts = self.get_company_facts(ticker)
        units = (facts.get("facts", {}).get(taxonomy, {}).get(tag, {}) or {}).get("units")
        return {"units": units} if units else {}

    def _single_tag_annual_series(self, ticker: str, tag: str, taxonomy: str = "us-gaap") -> dict:
        """{fiscal_year: value} for ONE tag, true-annual-duration points only,
        restated values resolved by most-recently-FILED wins."""
        units = self.get_concept(ticker, tag, taxonomy).get("units")
        if not units:
            return {}
        series = {}
        for unit_key, points in units.items():
            annual_points = [
                p for p in points
                if p.get("form") == "10-K" and p.get("fy") is not None
                and p.get("fp") == "FY" and p.get("val") is not None
                and _is_annual_duration(p)
            ]
            annual_points.sort(key=lambda p: p.get("filed", ""))
            for p in annual_points:
                series[p["fy"]] = p["val"]  # later-filed (restated) values overwrite earlier ones
        return series

    def _merged_annual_series(self, ticker: str, field: str) -> dict:
        """Merges every candidate tag for `field` into one {fiscal_year: value}
        dict -- a year is filled by whichever candidate tag covers it first
        in priority order, so no year is dropped just because a DIFFERENT
        tag happens to be checked first and has data for OTHER years."""
        merged = {}
        for tag in TAG_FALLBACKS.get(field, [field]):
            for fy, val in self._single_tag_annual_series(ticker, tag).items():
                if fy not in merged:
                    merged[fy] = val
        return merged

    def get_annual_value(self, ticker: str, field: str, fiscal_year: int, unit: str = "USD") -> float | None:
        """Resolve a schema field (e.g. 'revenue', 'total_assets') to a single
        annual 10-K value for the given fiscal year. Same signature as before;
        internally now uses the cached, merged, duration-filtered extraction."""
        return self._merged_annual_series(ticker, field).get(fiscal_year)

    def get_annual_statement(self, ticker: str, fiscal_year: int) -> dict:
        """Pulls every mapped field for one company-year. After the first
        call for a given ticker, this is fully in-memory (no more network
        calls) -- fetching all 4 years for one company costs exactly ONE
        companyfacts request, not ~80."""
        return {field: self.get_annual_value(ticker, field, fiscal_year) for field in TAG_FALLBACKS}


if __name__ == "__main__":
    # Example: pull Apple's FY2024 income-statement-relevant fields
    client = SecEdgarClient(user_agent="FROS Project your_email@example.com")
    result = client.get_annual_statement("AAPL", 2024)
    print(json.dumps(result, indent=2))
