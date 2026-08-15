"""
Shared DB writer for the dynamic (per-company) extraction pipeline.

Both the SEC extractor (data_sources/sec/build_real_dataset.py) and the
NSE extractor (data_sources/nse/build_real_dataset.py) produce
identically-shaped (income_rows, balance_rows, cf_rows) lists of dicts,
one dict per fiscal year. This module is the ONE place that knows how
to:

  1. Insert a row into `companies` for a newly-resolved company (or
     reuse the existing row if it's already there).
  2. Upsert that company's income_statement / balance_sheet /
     cash_flow_statement rows, tagged with data_source.

This replaces the old pattern of each source's load_real_financials.py
independently looping over a hardcoded ALL_TICKERS list and re-writing
this same DELETE+INSERT logic.
"""
import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[2]
DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/fros"
)  # localhost default preserves local-dev behavior; docker-compose overrides
   # this to point at the "db" service instead.
ENGINE = create_engine(DATABASE_URL)


def log(msg):
    print(f"[DB-WRITE] {msg}")


def apply_migration():
    """Idempotent -- safe to call on every run. Adds data_source tracking
    columns/tables if they don't already exist."""
    sql_path = ROOT / "sql" / "02_add_data_source_tracking.sql"
    if not sql_path.exists():
        return
    sql = sql_path.read_text()
    with ENGINE.connect() as conn:
        for stmt in sql.split(";"):
            if stmt.strip():
                conn.execute(text(stmt))
        conn.commit()


def _attr(details, key, default=None):
    """details may be a lookup.company_lookup.CompanyDetails dataclass
    or a plain dict -- support both without forcing callers to convert."""
    if hasattr(details, key):
        return getattr(details, key)
    if isinstance(details, dict):
        return details.get(key, default)
    return default


def ensure_company(details) -> int:
    """
    Insert the resolved company into `companies` if it isn't already
    there (matched by ticker), and return its company_id either way.

    `details` needs: ticker, name, exchange, country. sector/industry
    are optional -- unclassified is used when the extractor/lookup
    didn't determine them, and can be corrected later without
    affecting the extraction pipeline.
    """
    ticker = _attr(details, "ticker")
    name = _attr(details, "name")
    exchange = _attr(details, "exchange")
    country = _attr(details, "country")
    sector = _attr(details, "sector") or "Unclassified"
    industry = _attr(details, "industry") or "Unclassified"

    if not ticker or not name:
        raise ValueError(f"ensure_company needs at least ticker+name, got: {details!r}")

    with ENGINE.connect() as conn:
        existing = conn.execute(
            text("SELECT company_id FROM companies WHERE ticker = :t"), {"t": ticker}
        ).fetchone()
        if existing:
            return existing[0]

        result = conn.execute(text("""
            INSERT INTO companies (ticker, company_name, sector, industry, exchange, country)
            VALUES (:ticker, :name, :sector, :industry, :exchange, :country)
            RETURNING company_id
        """), {
            "ticker": ticker, "name": name, "sector": sector,
            "industry": industry, "exchange": exchange, "country": country,
        })
        conn.commit()
        company_id = result.fetchone()[0]
        log(f"Inserted new company {ticker} ({name}) -> company_id={company_id}")
        return company_id


def upsert_financials(company_id: int, income_rows, balance_rows, cf_rows, data_source: str):
    """
    Upserts one company's statements, replacing any existing rows for
    the same (company_id, fiscal_year) -- same delete-then-insert
    semantics the old per-source loaders used, just scoped to a single
    ticker instead of looping over the whole universe.
    """
    apply_migration()

    def _write(table, rows):
        if not rows:
            log(f"No rows to write for {table} (extractor returned none)")
            return
        df = pd.DataFrame(rows)
        df["company_id"] = company_id
        df["data_source"] = data_source
        df = df.drop(columns=[c for c in ("ticker",) if c in df.columns])

        with ENGINE.connect() as conn:
            for fy in df.fiscal_year.unique():
                conn.execute(text(f"""
                    DELETE FROM {table} WHERE company_id = :cid AND fiscal_year = :fy
                """), {"cid": company_id, "fy": int(fy)})
            conn.commit()

        df.to_sql(table, ENGINE, if_exists="append", index=False)
        log(f"Upserted {len(df)} rows -> {table}")

    _write("income_statement", income_rows)
    _write("balance_sheet", balance_rows)
    _write("cash_flow_statement", cf_rows)
