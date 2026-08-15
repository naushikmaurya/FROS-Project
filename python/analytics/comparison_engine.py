"""
STEP 4 -- Company Comparison Engine, Red-Flag Detection & Insight Generator

Provides reusable functions (not a CLI pipeline) that the dashboard and
report generator both call:
  - compare_companies(tickers, year)   -> side-by-side ratio table
  - sector_benchmark(sector, year)     -> sector average ratios
  - detect_red_flags(company_id, year) -> list of warning strings
  - generate_insights(company_id, year)-> list of plain-English observations
"""
import pandas as pd
from sqlalchemy import create_engine #type: ignore

import os
DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/fros"
)  # localhost default preserves local-dev behavior; docker-compose overrides
   # this to point at the "db" service instead, since containers can't reach
   # each other via localhost -- each has its own network namespace.
ENGINE = create_engine(DATABASE_URL)


def _ratios_with_meta():
    q = """
    SELECT c.ticker, c.company_name, c.sector, c.industry, r.*
    FROM financial_ratios r JOIN companies c ON c.company_id = r.company_id
    """
    return pd.read_sql(q, ENGINE)


def compare_companies(tickers, year):
    df = _ratios_with_meta()
    return df[(df.ticker.isin(tickers)) & (df.fiscal_year == year)].set_index("ticker")


def sector_benchmark(sector, year):
    df = _ratios_with_meta()
    sub = df[(df.sector == sector) & (df.fiscal_year == year)]
    numeric_cols = sub.select_dtypes(include="number").columns.tolist()

    numeric_cols = [
        c for c in numeric_cols
        if c not in ("company_id", "fiscal_year")
    ]

    return sub[numeric_cols].mean()


def detect_red_flags(ticker, year):
    df = _ratios_with_meta()
    row = df[(df.ticker == ticker) & (df.fiscal_year == year)]
    if row.empty:
        return [f"No data for {ticker} in {year}"]
    r = row.iloc[0]
    flags = []
    if r.current_ratio < 1.0:
        flags.append(f"Current ratio {r.current_ratio:.2f} < 1.0 — potential short-term liquidity strain")
    if r.debt_to_equity > 2.0:
        flags.append(f"Debt-to-equity {r.debt_to_equity:.2f} is elevated — high leverage risk")
    if pd.notna(r.interest_coverage) and r.interest_coverage < 3.0:
        flags.append(f"Interest coverage {r.interest_coverage:.2f}x is thin — earnings barely cover interest")
    if pd.notna(r.revenue_growth_yoy) and r.revenue_growth_yoy < 0:
        flags.append(f"Revenue declined {r.revenue_growth_yoy*100:.1f}% year-over-year")
    if r.net_margin < 0.02:
        flags.append(f"Net margin {r.net_margin*100:.1f}% is thin — limited profitability cushion")
    if pd.notna(r.fcf_margin) and r.fcf_margin < 0:
        flags.append("Negative free cash flow margin — cash burn")
    return flags or ["No material red flags detected"]


def generate_insights(ticker, year):
    df = _ratios_with_meta()
    row = df[(df.ticker == ticker) & (df.fiscal_year == year)]
    if row.empty:
        return []
    r = row.iloc[0]
    bench = sector_benchmark(r.sector, year)
    insights = []

    def vs_sector(metric, label, pct=True, higher_better=True):
        val, avg = r[metric], bench[metric]
        if pd.isna(val) or pd.isna(avg):
            return
        diff = val - avg
        direction = "above" if diff > 0 else "below"
        if (diff > 0) != higher_better and abs(diff) > 0:
            pass  # still report, just descriptive
        fmt = lambda x: f"{x*100:.1f}%" if pct else f"{x:.2f}"
        insights.append(f"{label} of {fmt(val)} is {direction} the {r.sector} sector average of {fmt(avg)}.")

    vs_sector("net_margin", "Net margin")
    vs_sector("roe", "Return on equity")
    vs_sector("revenue_growth_yoy", "Revenue growth")
    vs_sector("debt_to_equity", "Debt-to-equity", pct=False, higher_better=False)
    vs_sector("current_ratio", "Current ratio", pct=False)

    return insights


if __name__ == "__main__":
    print(compare_companies(["AAPL", "MSFT", "GOOGL"], 2024))
    print("\nRed flags for JPM 2024:", detect_red_flags("JPM", 2024))
    print("\nInsights for AAPL 2024:")
    for i in generate_insights("AAPL", 2024):
        print(" -", i)
