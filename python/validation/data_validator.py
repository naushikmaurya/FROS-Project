"""
Post-Load Data Validation Module

Runs a battery of integrity, accounting, and plausibility checks
against whatever is currently loaded in PostgreSQL (synthetic, real,
or mixed -- it doesn't care about data_source). This is the check that
was missing before: prior validation only ran *during* ETL load
(nulls/duplicates/positivity on the incoming CSV). This module re-checks
the *warehouse itself* after load, including cross-table and
cross-row rules that only make sense once everything is joined.

Usage:
    python3 data_validator.py                # validates whole DB
    python3 data_validator.py --ticker AAPL   # validates one company

Produces a markdown report at reports/validation_report.md and a
pass/fail summary printed to stdout.
"""
import argparse
import sys
from datetime import datetime
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text, bindparam

import os
DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/fros"
)  # localhost default preserves local-dev behavior; docker-compose overrides
   # this to point at the "db" service instead, since containers can't reach
   # each other via localhost -- each has its own network namespace.
ENGINE = create_engine(DATABASE_URL)
REPORT_PATH = Path(__file__).resolve().parents[2] / "reports" / "validation_report.md"

ACCOUNTING_TOLERANCE = 0.02   # 2% -- rounding + minor unmapped line items
GROWTH_SANITY_BOUND = 2.00    # flag >200% or <-90% YoY revenue growth as implausible
RATIO_BOUNDS = {
    "gross_margin":       (-0.5, 1.0),
    "operating_margin":   (-2.0, 1.0),
    "net_margin":         (-2.0, 1.0),
    "roe":                (-5.0, 5.0),
    "roa":                (-2.0, 1.0),
    "current_ratio":      (0.0, 20.0),
    "debt_to_equity":     (-5.0, 20.0),   # negative equity is real (e.g. AAPL) -- allow it
    "asset_turnover":     (0.0, 10.0),
}


class Check:
    def __init__(self, name, category):
        self.name = name
        self.category = category
        self.passed = True
        self.details = []

    def fail(self, detail):
        self.passed = False
        self.details.append(detail)

    def to_row(self):
        status = "PASS" if self.passed else "FAIL"
        detail_str = "; ".join(self.details[:5])
        if len(self.details) > 5:
            detail_str += f" ... (+{len(self.details)-5} more)"
        return dict(category=self.category, check=self.name, status=status, details=detail_str)


def load_tables(ticker=None):
    if ticker:
        companies = pd.read_sql(
            text("SELECT * FROM companies c WHERE c.ticker = :ticker"),
            ENGINE, params={"ticker": ticker},
        )
    else:
        companies = pd.read_sql("SELECT * FROM companies c", ENGINE)

    ids = companies.company_id.tolist() or [-1]
    # bindparam(..., expanding=True) safely parameterizes a variable-length
    # IN (...) list -- no raw tuple/string interpolation of company_id values.
    id_param = bindparam("ids", expanding=True)

    def read_filtered(table, **kwargs):
        # `table` is f-string-interpolated because SQL parameter binding
        # can't parameterize identifiers -- safe here because every call
        # below passes a fixed literal string, never external input.
        query = text(f"SELECT * FROM {table} WHERE company_id IN :ids").bindparams(id_param)
        return pd.read_sql(query, ENGINE, params={"ids": ids}, **kwargs)

    income = read_filtered("income_statement")
    balance = read_filtered("balance_sheet")
    cashflow = read_filtered("cash_flow_statement")
    prices = read_filtered("stock_prices", parse_dates=["price_date"])
    ratios = read_filtered("financial_ratios")
    return companies, income, balance, cashflow, prices, ratios


def check_no_duplicate_tickers(companies):
    c = Check("No duplicate tickers", "Integrity")
    dupes = companies[companies.duplicated("ticker", keep=False)]
    if not dupes.empty:
        c.fail(f"{dupes.ticker.nunique()} duplicated tickers: {sorted(dupes.ticker.unique())}")
    return c


def check_no_missing_required(df, cols, label):
    c = Check(f"No missing values -- {label}", "Integrity")
    for col in cols:
        n = df[col].isnull().sum()
        if n:
            c.fail(f"{n} nulls in {label}.{col}")
    return c


def check_no_duplicate_keys(df, subset, label):
    c = Check(f"No duplicate keys -- {label}", "Integrity")
    dupes = df.duplicated(subset=subset).sum()
    if dupes:
        c.fail(f"{dupes} duplicate rows on {subset} in {label}")
    return c


def check_foreign_keys(companies, *tables_and_labels):
    c = Check("Foreign key integrity", "Integrity")
    valid_ids = set(companies.company_id)
    for df, label in tables_and_labels:
        orphans = set(df.company_id) - valid_ids
        if orphans:
            c.fail(f"{label} has {len(orphans)} company_id(s) with no matching company: {orphans}")
    return c


def check_accounting_identity(balance, companies):
    c = Check("Assets = Liabilities + Equity", "Accounting")
    merged = balance.merge(companies[["company_id", "ticker"]], on="company_id")
    for _, r in merged.iterrows():
        if pd.isna(r.total_assets) or pd.isna(r.total_liabilities) or pd.isna(r.total_equity):
            continue
        if r.total_assets == 0:
            continue
        diff = abs(r.total_assets - (r.total_liabilities + r.total_equity))
        if diff / r.total_assets > ACCOUNTING_TOLERANCE:
            c.fail(f"{r.ticker} FY{r.fiscal_year}: diff {diff/r.total_assets:.1%} "
                   f"(Assets={r.total_assets:,.0f}, L+E={r.total_liabilities+r.total_equity:,.0f})")
    return c


def check_gross_profit_le_revenue(income, companies):
    c = Check("Gross Profit <= Revenue", "Accounting")
    merged = income.merge(companies[["company_id", "ticker"]], on="company_id")
    bad = merged[(merged.gross_profit.notna()) & (merged.gross_profit > merged.revenue)]
    for _, r in bad.iterrows():
        c.fail(f"{r.ticker} FY{r.fiscal_year}: gross_profit {r.gross_profit:,.0f} > revenue {r.revenue:,.0f}")
    return c


def check_net_income_le_revenue(income, companies):
    c = Check("Net Income <= Revenue", "Accounting")
    merged = income.merge(companies[["company_id", "ticker"]], on="company_id")
    bad = merged[(merged.net_income.notna()) & (merged.net_income > merged.revenue) & (merged.revenue > 0)]
    for _, r in bad.iterrows():
        c.fail(f"{r.ticker} FY{r.fiscal_year}: net_income {r.net_income:,.0f} > revenue {r.revenue:,.0f}")
    return c


def check_positive_prices(prices, companies):
    c = Check("Stock prices > 0", "Plausibility")
    merged = prices.merge(companies[["company_id", "ticker"]], on="company_id")
    for col in ["open_price", "high_price", "low_price", "close_price"]:
        bad = merged[merged[col] <= 0]
        for _, r in bad.iterrows():
            c.fail(f"{r.ticker} {r.price_date.date()}: {col}={r[col]}")
    return c


def check_ohlc_consistency(prices, companies):
    c = Check("High >= Open,Close,Low and Low <= Open,Close", "Plausibility")
    merged = prices.merge(companies[["company_id", "ticker"]], on="company_id")
    bad = merged[
        (merged.high_price < merged.open_price) | (merged.high_price < merged.close_price) |
        (merged.high_price < merged.low_price) |
        (merged.low_price > merged.open_price) | (merged.low_price > merged.close_price)
    ]
    for _, r in bad.iterrows():
        c.fail(f"{r.ticker} {r.price_date.date()}: O={r.open_price} H={r.high_price} L={r.low_price} C={r.close_price}")
    return c


def check_no_duplicate_price_dates(prices, companies):
    c = Check("No duplicate (company, date) in stock_prices", "Integrity")
    dupes = prices.duplicated(subset=["company_id", "price_date"]).sum()
    if dupes:
        c.fail(f"{dupes} duplicate company/date rows")
    return c


def check_revenue_growth_sanity(income, companies):
    c = Check(f"Revenue growth within ±{GROWTH_SANITY_BOUND:.0%}", "Plausibility")
    merged = income.merge(companies[["company_id", "ticker"]], on="company_id").sort_values(["ticker", "fiscal_year"])
    for ticker, g in merged.groupby("ticker"):
        g = g.sort_values("fiscal_year")
        prev_rev = None
        for _, r in g.iterrows():
            if prev_rev and prev_rev > 0:
                growth = (r.revenue - prev_rev) / prev_rev
                if abs(growth) > GROWTH_SANITY_BOUND:
                    c.fail(f"{ticker} FY{r.fiscal_year}: revenue growth {growth:.0%} exceeds sanity bound")
            prev_rev = r.revenue
    return c


def check_ratio_plausibility(ratios, companies):
    c = Check("Ratios within plausible bounds", "Plausibility")
    merged = ratios.merge(companies[["company_id", "ticker"]], on="company_id")
    for metric, (lo, hi) in RATIO_BOUNDS.items():
        if metric not in merged.columns:
            continue
        bad = merged[(merged[metric].notna()) & ((merged[metric] < lo) | (merged[metric] > hi))]
        for _, r in bad.iterrows():
            c.fail(f"{r.ticker} FY{r.fiscal_year}: {metric}={r[metric]:.2f} outside [{lo},{hi}]")
    return c


def run_all(ticker=None):
    companies, income, balance, cashflow, prices, ratios = load_tables(ticker)
    checks = [
        check_no_duplicate_tickers(companies),
        check_no_missing_required(income, ["revenue", "net_income"], "income_statement"),
        check_no_missing_required(balance, ["total_assets", "total_equity"], "balance_sheet"),
        check_no_duplicate_keys(income, ["company_id", "fiscal_year"], "income_statement"),
        check_no_duplicate_keys(balance, ["company_id", "fiscal_year"], "balance_sheet"),
        check_foreign_keys(companies, (income, "income_statement"), (balance, "balance_sheet"),
                            (cashflow, "cash_flow_statement"), (prices, "stock_prices")),
        check_accounting_identity(balance, companies),
        check_gross_profit_le_revenue(income, companies),
        check_net_income_le_revenue(income, companies),
        check_positive_prices(prices, companies),
        check_ohlc_consistency(prices, companies),
        check_no_duplicate_price_dates(prices, companies),
        check_revenue_growth_sanity(income, companies),
        check_ratio_plausibility(ratios, companies),
    ]
    return checks, companies


def write_report(checks, companies, ticker=None):
    rows = [c.to_row() for c in checks]
    df = pd.DataFrame(rows)
    n_pass = (df.status == "PASS").sum()
    n_fail = (df.status == "FAIL").sum()

    lines = []
    lines.append("# FROS Data Validation Report")
    lines.append(f"\nGenerated: {datetime.now().isoformat(timespec='seconds')}")
    lines.append(f"Scope: {'ticker ' + ticker if ticker else f'{len(companies)} companies (full warehouse)'}")
    lines.append(f"\n**Result: {n_pass}/{len(df)} checks passed, {n_fail} failed**\n")

    for category in df.category.unique():
        lines.append(f"## {category}")
        lines.append("| Check | Status | Details |")
        lines.append("|---|---|---|")
        for _, r in df[df.category == category].iterrows():
            mark = "✅" if r.status == "PASS" else "❌"
            lines.append(f"| {r['check']} | {mark} {r.status} | {r.details or '-'} |")
        lines.append("")

    REPORT_PATH.parent.mkdir(exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines))
    return df, n_pass, n_fail


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ticker", default=None, help="Validate a single ticker instead of the whole warehouse")
    args = parser.parse_args()

    checks, companies = run_all(args.ticker)
    df, n_pass, n_fail = write_report(checks, companies, args.ticker)

    print(df.to_string(index=False))
    print(f"\n{n_pass}/{len(df)} checks passed, {n_fail} failed.")
    print(f"Report written to {REPORT_PATH}")
    sys.exit(1 if n_fail else 0)


if __name__ == "__main__":
    main()
