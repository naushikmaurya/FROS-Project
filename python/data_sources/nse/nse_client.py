"""
NSE (India) client.

IMPORTANT LIMITATION -- read before wiring this into production:
------------------------------------------------------------------
SEC EDGAR publishes every US filer's financial statements as
structured XBRL data via a free, documented, public API. NSE has NO
equivalent free API for structured historical income statement /
balance sheet / cash flow data. What NSE's public endpoints DO give
you (unauthenticated, best-effort, subject to change/blocking without
notice):

  - Symbol/company search (implemented below: search_symbol)
  - Live/delayed quote + basic company metadata

What they do NOT give you: multi-year structured financial statements
comparable to SEC's companyfacts.json. To get real numbers for the
NSE side of this pipeline, you have three realistic options, in order
of reliability:

  1. BSE/NSE XBRL corporate filings -- listed Indian companies file
     structured XBRL financial results with BSE/NSE each quarter.
     These are downloadable but need a dedicated parser per filing
     format (not a single clean JSON endpoint like SEC's).
  2. A paid data vendor (Screener.in API, Tijori Finance, Capitaline,
     Refinitiv, etc.) -- fastest path to reliable multi-year data.
  3. Scraping annual report PDFs -- most fragile, avoid if possible.

get_annual_statement() below is therefore a STUB: it returns the same
field shape build_real_dataset.py expects, with every value set to
None, so the pipeline is architecturally wired end-to-end (lookup ->
dispatch -> extract -> load -> dashboard) without silently inventing
numbers. Replace its body with a call to whichever of the three
options above you choose before relying on it for real research.

NSE's site also actively rate-limits/blocks non-browser traffic more
aggressively than SEC does; requests here use a warmed-up session
(homepage visit first, for cookies) as a common workaround, but this
was written and NOT verified against live nseindia.com from this
sandbox (no network access here) -- test it from an environment with
normal internet access before relying on it.
"""
import time

import requests

BASE = "https://www.nseindia.com"
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept": "application/json",
}

# Same standardized field set SEC's TAG_FALLBACKS keys map to -- keep
# this in sync with sec_edgar_client.TAG_FALLBACKS so build_real_dataset.py's
# derive_row() works unmodified regardless of source.
FIELDS = [
    "revenue", "cost_of_revenue", "operating_income", "interest_expense",
    "net_income", "eps_diluted", "shares_diluted", "cash_and_equivalents",
    "accounts_receivable", "inventory", "total_current_assets", "ppe_net",
    "total_assets", "accounts_payable", "total_current_liabilities",
    "long_term_debt", "total_liabilities", "total_equity",
    "operating_cash_flow", "capital_expenditure", "dividends_paid",
]


class NseClient:
    def __init__(self, requests_per_second: float = 3.0):
        self.min_interval = 1.0 / requests_per_second
        self._last_call = 0.0
        self.session = requests.Session()
        self.session.headers.update(_HEADERS)
        self._warmed_up = False

    def _warm_up(self):
        """NSE's API endpoints reject requests without cookies set by a
        prior visit to the site itself -- fetch the homepage once to
        pick those up before calling any /api/ endpoint."""
        if self._warmed_up:
            return
        self.session.get(BASE, timeout=15)
        self._warmed_up = True

    def _get(self, path: str) -> dict:
        self._warm_up()
        elapsed = time.time() - self._last_call
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        r = self.session.get(f"{BASE}{path}", timeout=15)
        self._last_call = time.time()
        if r.status_code != 200:
            return {}
        try:
            return r.json()
        except ValueError:
            return {}

    def search(self, query: str) -> list[dict]:
        """Raw NSE autocomplete search results for a name/symbol fragment."""
        data = self._get(f"/api/search/autocomplete?q={requests.utils.quote(query)}")
        return data.get("symbols", []) if isinstance(data, dict) else []

    def get_annual_statement(self, ticker: str, fiscal_year: int) -> dict:
        """
        STUB -- see module docstring. Returns the standardized field
        shape with every value None so the rest of the pipeline
        (derive_row, db_writer) runs end-to-end without fabricating
        financial figures. Wire this up to a real XBRL/vendor source
        before using it for actual research output.
        """
        print(f"  [nse_client] NOTE: no real financials source wired up yet "
              f"for {ticker} FY{fiscal_year} -- returning empty fields. "
              f"See nse_client.py module docstring for options.")
        return {field: None for field in FIELDS}


def search_symbol(query: str) -> dict | None:
    """
    Resolve a free-text company name/fragment to an NSE symbol.
    Returns {"ticker": ..., "name": ...} or None if nothing matched.
    Used by python/lookup/company_lookup.py as the fallback path for
    Indian companies not already in its known-company shortcut map.
    """
    client = NseClient()
    results = client.search(query)
    if not results:
        return None
    best = results[0]
    return {
        "ticker": best.get("symbol", "").upper(),
        "name": best.get("symbol_info") or best.get("symbol", ""),
    }


if __name__ == "__main__":
    import sys
    q = " ".join(sys.argv[1:]) or input("Search NSE for: ")
    print(search_symbol(q))
