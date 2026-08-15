"""
Company Lookup
==============
Single entry point for resolving a free-text company name (or ticker)
into a canonical identity: name, ticker, exchange, country, and which
data source extractor should handle it.

This is what replaces the old model of iterating over a hardcoded
company list (python/etl/company_master.py). Any company -- not just
the Version-1 16 -- can now be researched, because resolution happens
live against SEC's public company directory (for US tickers) with a
small NSE shortcut map + symbol search as a fallback for India.

Usage:
    from lookup.company_lookup import resolve_company

    details = resolve_company("Apple")
    # CompanyDetails(name="Apple Inc.", ticker="AAPL",
    #                 exchange="NASDAQ/NYSE", country="USA", source="SEC")

    details = resolve_company("Reliance")
    # CompanyDetails(name="Reliance Industries Ltd", ticker="RELIANCE",
    #                 exchange="NSE", country="India", source="NSE")
"""
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional

_SEC_DIR = Path(__file__).resolve().parents[1] / "data_sources" / "sec"
_NSE_DIR = Path(__file__).resolve().parents[1] / "data_sources" / "nse"
for _p in (_SEC_DIR, _NSE_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


@dataclass
class CompanyDetails:
    name: str
    ticker: str
    exchange: str
    country: str
    source: str  # "SEC" or "NSE"

    def as_dict(self) -> dict:
        return asdict(self)


class CompanyNotFoundError(Exception):
    pass


# Convenience shortcuts for common Indian companies, so the common case
# doesn't need a network round trip. This is a SEED, not a hardcoded
# universe -- anything not in this dict still resolves through
# nse_client.search_symbol() (see _resolve_indian below), and any
# US ticker/name resolves through SEC's live company directory
# regardless of what's in this file.
_KNOWN_INDIAN_COMPANIES = {
    "reliance": ("RELIANCE", "Reliance Industries Ltd"),
    "reliance industries": ("RELIANCE", "Reliance Industries Ltd"),
    "tcs": ("TCS", "Tata Consultancy Services Ltd"),
    "tata consultancy services": ("TCS", "Tata Consultancy Services Ltd"),
    "infosys": ("INFY", "Infosys Ltd"),
    "hdfc bank": ("HDFCBANK", "HDFC Bank Ltd"),
    "icici bank": ("ICICIBANK", "ICICI Bank Ltd"),
    "wipro": ("WIPRO", "Wipro Ltd"),
    "hindustan unilever": ("HINDUNILVR", "Hindustan Unilever Ltd"),
    "state bank of india": ("SBIN", "State Bank of India"),
    "sbi": ("SBIN", "State Bank of India"),
    "bharti airtel": ("BHARTIARTL", "Bharti Airtel Ltd"),
}


def _looks_like_indian_query(query: str) -> bool:
    q = query.strip().lower()
    if q in _KNOWN_INDIAN_COMPANIES:
        return True
    if q.upper().endswith(".NS") or q.upper().endswith(".BO"):
        return True
    return False


def resolve_company(query: str, user_agent: Optional[str] = None) -> CompanyDetails:
    """
    Resolve a company name or ticker to its canonical details and the
    data source that should extract its financials.

    Resolution order:
      1. Known-Indian-company shortcut map (fast path, no network).
      2. SEC EDGAR's live company directory (covers essentially every
         US-listed company -- not just a fixed list).
      3. NSE symbol search, as a fallback for anything SEC doesn't
         recognize.

    Raises CompanyNotFoundError if nothing matches either source.
    """
    query = query.strip()
    if not query:
        raise CompanyNotFoundError("Empty company name/ticker provided")

    if _looks_like_indian_query(query):
        result = _resolve_indian(query, required=False)
        if result is not None:
            return result

    sec_match = _resolve_sec(query, user_agent=user_agent)
    if sec_match is not None:
        return sec_match

    nse_match = _resolve_indian(query, required=False)
    if nse_match is not None:
        return nse_match

    raise CompanyNotFoundError(
        f"Could not resolve '{query}' to a known company on SEC EDGAR or NSE. "
        f"Try the exact ticker symbol."
    )


def _resolve_sec(query: str, user_agent: Optional[str]) -> Optional[CompanyDetails]:
    from sec_edgar_client import SecEdgarClient

    # find_company only hits SEC's public ticker directory (not a
    # per-company data pull), but SEC still requires a descriptive
    # User-Agent header on every request.
    client = SecEdgarClient(user_agent=user_agent or "FROS Lookup fros-lookup@example.com")
    match = client.find_company(query)
    if match is None:
        return None
    return CompanyDetails(
        name=match["name"],
        ticker=match["ticker"],
        exchange="NASDAQ/NYSE",
        country="USA",
        source="SEC",
    )


def _resolve_indian(query: str, required: bool = True) -> Optional[CompanyDetails]:
    q = query.strip().lower()
    for suffix in (".ns", ".bo"):
        if q.endswith(suffix):
            q = q[: -len(suffix)]

    if q in _KNOWN_INDIAN_COMPANIES:
        ticker, name = _KNOWN_INDIAN_COMPANIES[q]
        return CompanyDetails(name=name, ticker=ticker, exchange="NSE", country="India", source="NSE")

    try:
        from nse_client import search_symbol
    except ImportError:
        if required:
            raise CompanyNotFoundError(f"NSE client not available to resolve '{query}'")
        return None

    match = search_symbol(query)
    if match is None:
        if required:
            raise CompanyNotFoundError(f"Could not resolve '{query}' on NSE")
        return None
    return CompanyDetails(
        name=match["name"], ticker=match["ticker"], exchange="NSE",
        country="India", source="NSE",
    )


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or input("Company name or ticker: ")
    try:
        print(resolve_company(q).as_dict())
    except CompanyNotFoundError as e:
        print(f"Not found: {e}")
