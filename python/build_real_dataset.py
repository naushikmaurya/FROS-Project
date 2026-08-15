"""
FROS -- dynamic company entry point.

    python3 python/build_real_dataset.py

This is what you now run instead of directly invoking
data_sources/sec/build_real_dataset.py for a fixed company universe.
It:

  1. Asks for a company name (or ticker).
  2. Resolves it via python/lookup/company_lookup.py -- determines the
     canonical ticker, exchange, country, and which source (SEC/NSE)
     covers it.
  3. Routes to the matching extractor via python/data_sources/dispatcher.py.
  4. Inserts the company into `companies` (if new) and upserts its
     financials, via python/data_sources/db_writer.py.
  5. The Streamlit dashboard (dashboard/app.py) picks up the new
     company automatically on next load -- it already reads the
     `companies` table dynamically, no dashboard changes needed.

No hardcoded company list is touched anywhere in this flow.
python/etl/company_master.py is no longer imported by any part of the
real-data pipeline; it remains only as an optional one-time seed
script for the synthetic demo dataset (see python/etl/load_to_postgres.py).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lookup"))
sys.path.insert(0, str(Path(__file__).resolve().parent / "data_sources"))

from company_lookup import resolve_company, CompanyNotFoundError
from dispatcher import extract_financials
import db_writer

YEARS = [2021, 2022, 2023, 2024]


def run(company_query: str, user_agent: str | None = None, years=None):
    years = years or YEARS

    print(f"Resolving '{company_query}'...")
    details = resolve_company(company_query, user_agent=user_agent)
    print(f"  -> {details.name} ({details.ticker}, {details.exchange}, "
          f"{details.country}) via {details.source}")

    print(f"Extracting financials via {details.source}...")
    income_rows, balance_rows, cf_rows = extract_financials(details, years, user_agent=user_agent)

    if not income_rows:
        print(f"No usable financial data returned for {details.ticker}. "
              f"Nothing was written to the database.")
        return details

    company_id = db_writer.ensure_company(details)
    db_writer.upsert_financials(
        company_id, income_rows, balance_rows, cf_rows,
        data_source=details.source,
    )
    print(f"Done. {details.ticker} is now in the companies table and will "
          f"appear in the dashboard's company selector on next refresh.")
    return details


def main():
    print("Financial Research Operating System")
    company_query = " ".join(sys.argv[1:]).strip() or input("Enter Company Name: ").strip()
    user_agent = input("Enter SEC User-Agent (Name email@example.com) -- used only "
                        "for US companies, press enter to skip for India-only lookups: ").strip() or None

    try:
        run(company_query, user_agent=user_agent)
    except CompanyNotFoundError as e:
        print(f"Could not resolve '{company_query}': {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
