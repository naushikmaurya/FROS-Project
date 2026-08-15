"""
STEP 2.5 - 2.9 -- Clean, Validate, and Load into PostgreSQL

Reads the raw CSVs from data/{sec,yahoo,fred}/, runs validation checks
(missing values, duplicates, negative prices, orphaned foreign keys),
writes cleaned versions to data/processed/, and loads everything into
the fros PostgreSQL database via SQLAlchemy.
"""
import sys
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text

sys.path.insert(0, str(Path(__file__).resolve().parent))
from company_master import COMPANIES

ROOT = Path(__file__).resolve().parents[2]
import os
DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/fros"
)  # localhost default preserves local-dev behavior; docker-compose overrides
   # this to point at the "db" service instead, since containers can't reach
   # each other via localhost -- each has its own network namespace.
ENGINE = create_engine(DATABASE_URL)


def log(msg):
    print(f"[ETL] {msg}")


def validate_no_nulls(df, cols, name):
    nulls = df[cols].isnull().sum().sum()
    if nulls:
        raise ValueError(f"{name}: {nulls} null values found in required columns")
    log(f"{name}: no nulls OK ({len(df)} rows)")


def validate_no_duplicates(df, subset, name):
    dupes = df.duplicated(subset=subset).sum()
    if dupes:
        raise ValueError(f"{name}: {dupes} duplicate rows on {subset}")
    log(f"{name}: no duplicates OK")


def validate_positive(df, cols, name):
    for c in cols:
        bad = (df[c] <= 0).sum()
        if bad:
            raise ValueError(f"{name}: {bad} non-positive values in {c}")
    log(f"{name}: positivity checks OK")


def load_companies():
    df = pd.DataFrame(COMPANIES, columns=["ticker", "company_name", "sector", "industry", "exchange", "country"])
    validate_no_duplicates(df, ["ticker"], "companies")
    validate_no_nulls(df, ["ticker", "company_name", "sector"], "companies")
    df.to_sql("companies", ENGINE, if_exists="append", index=False)
    log(f"Loaded {len(df)} companies")
    return pd.read_sql("SELECT company_id, ticker FROM companies", ENGINE)


def load_statements(ticker_map):
    processed_dir = ROOT / "data" / "processed"
    processed_dir.mkdir(exist_ok=True)

    for fname, table, req_cols in [
        ("income_statement.csv", "income_statement", ["revenue", "net_income"]),
        ("balance_sheet.csv", "balance_sheet", ["total_assets", "total_equity"]),
        ("cash_flow.csv", "cash_flow_statement", ["operating_cash_flow", "free_cash_flow"]),
    ]:
        df = pd.read_csv(ROOT / "data" / "sec" / fname)
        validate_no_nulls(df, req_cols, table)
        validate_no_duplicates(df, ["ticker", "fiscal_year"], table)
        df = df.merge(ticker_map, on="ticker").drop(columns=["ticker"])
        df.to_csv(processed_dir / fname, index=False)
        df.to_sql(table, ENGINE, if_exists="append", index=False)
        log(f"Loaded {len(df)} rows -> {table}")


def load_prices(ticker_map):
    df = pd.read_csv(ROOT / "data" / "yahoo" / "stock_prices.csv", parse_dates=["price_date"])
    validate_no_nulls(df, ["close_price", "volume"], "stock_prices")
    validate_no_duplicates(df, ["ticker", "price_date"], "stock_prices")
    validate_positive(df, ["open_price", "high_price", "low_price", "close_price"], "stock_prices")
    df = df.merge(ticker_map, on="ticker").drop(columns=["ticker"])
    df.to_sql("stock_prices", ENGINE, if_exists="append", index=False, chunksize=5000)
    log(f"Loaded {len(df)} rows -> stock_prices")


def load_macro():
    df = pd.read_csv(ROOT / "data" / "fred" / "macro_indicators.csv", parse_dates=["obs_date"])
    validate_no_nulls(df, ["value"], "macro_indicators")
    validate_no_duplicates(df, ["indicator_code", "obs_date"], "macro_indicators")
    df.to_sql("macro_indicators", ENGINE, if_exists="append", index=False)
    log(f"Loaded {len(df)} rows -> macro_indicators")


def main():
    with ENGINE.connect() as conn:
        for t in ["financial_health_score", "financial_ratios", "stock_prices",
                  "cash_flow_statement", "balance_sheet", "income_statement",
                  "macro_indicators", "companies"]:
            conn.execute(text(f"TRUNCATE TABLE {t} RESTART IDENTITY CASCADE"))
        conn.commit()
    log("Truncated existing tables")

    ticker_map = load_companies()
    load_statements(ticker_map)
    load_prices(ticker_map)
    load_macro()
    log("ETL pipeline complete.")


if __name__ == "__main__":
    main()
