"""
Loads one NSE-listed company's rows (from build_real_dataset.py in
this folder) into PostgreSQL, inserting it into `companies` first if
it isn't already there. Marks data_source = 'NSE'.

Mirrors data_sources/sec/load_real_financials.py -- see that file's
docstring for the general pattern. Both delegate the actual DB work
to data_sources/db_writer.py so the insert/upsert logic exists in
exactly one place.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # data_sources/
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lookup"))
sys.path.insert(0, str(Path(__file__).resolve().parent))       # nse/

import db_writer
from company_lookup import resolve_company, CompanyNotFoundError
from build_real_dataset import build_rows_for_ticker


def log(msg):
    print(f"[NSE-LOAD] {msg}")


def load_ticker(ticker: str):
    ticker = ticker.strip().upper()

    try:
        details = resolve_company(ticker)
    except CompanyNotFoundError as e:
        log(f"Could not resolve '{ticker}' via company_lookup ({e}); "
            f"inserting with minimal placeholder details instead.")
        details = {"ticker": ticker, "name": ticker, "exchange": "NSE", "country": "India"}

    company_id = db_writer.ensure_company(details)
    income_rows, balance_rows, cf_rows = build_rows_for_ticker(ticker)
    db_writer.upsert_financials(company_id, income_rows, balance_rows, cf_rows, data_source="NSE")
    log(f"Done loading {ticker}. Re-run python/analytics/ratio_engine.py to recompute ratios.")


def main():
    ticker = sys.argv[1] if len(sys.argv) > 1 else input("Enter NSE symbol to load (e.g. RELIANCE): ")
    load_ticker(ticker)


if __name__ == "__main__":
    main()
