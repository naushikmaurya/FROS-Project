"""
Loads data/sec_real/*.csv (produced by build_real_dataset.py) into
PostgreSQL for ONE ticker, inserting that company into `companies`
first if it isn't already there. Marks data_source = 'SEC_EDGAR' on
every row it touches.

CHANGE vs the original version of this file: it used to import
ALL_TICKERS from python/etl/company_master.py and loop over the whole
Version-1 universe, deleting/re-inserting every one of those 16
companies' rows on every run. It now takes a single ticker (CLI arg
or prompt) and only touches that company's rows -- company_master.py
is no longer imported here at all.

The actual "insert company if missing" + "upsert financials" logic now
lives in python/data_sources/db_writer.py, shared with the NSE loader,
instead of being duplicated in every source-specific loader.

Normal usage is via the top-level orchestrator (python/build_real_dataset.py),
which calls build_rows_for_ticker() and db_writer directly without a
CSV round-trip. This script remains for standalone/manual use, e.g.
re-loading a CSV someone already generated.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))       # data_sources/
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lookup"))

import db_writer
from company_lookup import resolve_company, CompanyNotFoundError

ROOT = Path(__file__).resolve().parents[3]


def log(msg):
    print(f"[SEC-LOAD] {msg}")


def load_ticker(ticker: str, user_agent: str | None = None):
    ticker = ticker.strip().upper()

    details = None
    try:
        details = resolve_company(ticker, user_agent=user_agent)
    except CompanyNotFoundError as e:
        log(f"Could not resolve '{ticker}' via company_lookup ({e}); "
            f"inserting with minimal placeholder details instead.")
        details = {"ticker": ticker, "name": ticker, "exchange": "NASDAQ/NYSE", "country": "USA"}

    company_id = db_writer.ensure_company(details)

    income_rows, balance_rows, cf_rows = [], [], []
    for name, target in [("income_statement.csv", income_rows),
                          ("balance_sheet.csv", balance_rows),
                          ("cash_flow.csv", cf_rows)]:
        path = ROOT / "data" / "sec_real" / name
        if not path.exists():
            log(f"SKIP {name}: not found (run build_real_dataset.py first)")
            continue
        df = pd.read_csv(path)
        df = df[df.ticker == ticker]
        target.extend(df.to_dict(orient="records"))

    db_writer.upsert_financials(company_id, income_rows, balance_rows, cf_rows, data_source="SEC_EDGAR")
    log(f"Done loading {ticker}. Re-run python/analytics/ratio_engine.py to recompute ratios.")


def main():
    ticker = sys.argv[1] if len(sys.argv) > 1 else input("Enter ticker to load (e.g. AAPL): ")
    load_ticker(ticker)


if __name__ == "__main__":
    main()
