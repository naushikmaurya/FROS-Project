"""
Builds real income_statement / balance_sheet / cash_flow rows for a
SINGLE company from live SEC EDGAR data, in the exact shape
load_to_postgres.py / db_writer.py expect.

CHANGE vs the original version of this file: this used to loop over
python/etl/company_master.py's hardcoded 16-company universe
(ALL_TICKERS). It no longer imports company_master at all -- the
universe is whatever ticker/company the user (or the top-level
python/build_real_dataset.py orchestrator) asks for. The core
extraction logic (derive_row) is unchanged.

Can still be run directly for a single SEC ticker:

    python3 build_real_dataset.py AAPL

...but the normal entry point is now the top-level orchestrator at
python/build_real_dataset.py, which resolves a company NAME (not just
a ticker) via python/lookup/company_lookup.py and routes to whichever
extractor (this one, or data_sources/nse/build_real_dataset.py)
matches the company's country.
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sec_edgar_client import SecEdgarClient

YEARS = [2021, 2022, 2023, 2024]  # 2020 excluded: many filers restated
                                    # ASC 606 revenue recognition around then,
                                    # and it can't have YoY growth anyway.

ACCOUNTING_TOLERANCE = 0.02  # 2% -- covers rounding + minor items like
                              # temporary equity that some filers exclude


def derive_row(ticker, year, raw):
    """Map raw SEC fields onto the FROS schema, deriving fields SEC doesn't
    tag directly (gross_profit, operating_expenses, pretax_income, tax_expense)."""
    revenue = raw["revenue"]
    cost_of_revenue = raw["cost_of_revenue"]
    if revenue is None:
        return None, None, None  # can't build a usable row without revenue

    gross_profit = (revenue - cost_of_revenue) if cost_of_revenue is not None else None
    operating_income = raw["operating_income"]
    operating_expenses = (gross_profit - operating_income) if gross_profit is not None and operating_income is not None else None
    interest_expense = raw["interest_expense"] or 0
    pretax_income = (operating_income - interest_expense) if operating_income is not None else None
    net_income = raw["net_income"]
    tax_expense = (pretax_income - net_income) if pretax_income is not None and net_income is not None else None

    income_row = dict(
        ticker=ticker, fiscal_year=year, revenue=revenue, cost_of_revenue=cost_of_revenue,
        gross_profit=gross_profit, operating_expenses=operating_expenses,
        operating_income=operating_income, interest_expense=interest_expense,
        pretax_income=pretax_income, tax_expense=tax_expense, net_income=net_income,
        eps_diluted=raw["eps_diluted"], shares_diluted=raw["shares_diluted"],
    )

    total_assets = raw["total_assets"]
    total_liabilities = raw["total_liabilities"]
    total_equity = raw["total_equity"]
    # accounting identity check: Assets = Liabilities + Equity
    if total_assets and total_liabilities is not None and total_equity is not None:
        diff = abs(total_assets - (total_liabilities + total_equity))
        if diff / total_assets > ACCOUNTING_TOLERANCE:
            print(f"  WARNING {ticker} FY{year}: Assets != Liabilities+Equity "
                  f"(diff {diff/total_assets:.1%}) -- flagging, not blocking")
    elif total_assets and total_equity is not None and total_liabilities is None:
        # some filers don't tag total Liabilities directly; derive it
        total_liabilities = total_assets - total_equity

    balance_row = dict(
        ticker=ticker, fiscal_year=year,
        cash_and_equivalents=raw["cash_and_equivalents"], short_term_investments=None,
        accounts_receivable=raw["accounts_receivable"], inventory=raw["inventory"],
        total_current_assets=raw["total_current_assets"], ppe_net=raw["ppe_net"],
        goodwill_intangibles=None, total_assets=total_assets,
        accounts_payable=raw["accounts_payable"], short_term_debt=None,
        total_current_liabilities=raw["total_current_liabilities"],
        long_term_debt=raw["long_term_debt"], total_liabilities=total_liabilities,
        total_equity=total_equity,
    )

    ocf = raw["operating_cash_flow"]
    capex = raw["capital_expenditure"]
    free_cash_flow = (ocf - capex) if ocf is not None and capex is not None else None
    cf_row = dict(
        ticker=ticker, fiscal_year=year, operating_cash_flow=ocf, capital_expenditure=capex,
        free_cash_flow=free_cash_flow, investing_cash_flow=None, financing_cash_flow=None,
        dividends_paid=raw["dividends_paid"], net_change_in_cash=None,
    )
    return income_row, balance_row, cf_row


def build_rows_for_ticker(ticker: str, years=None, user_agent: str | None = None):
    """
    Pull and derive income/balance/cash-flow rows for ONE ticker across
    `years`. This is the function data_sources/dispatcher.py calls --
    keep its signature stable (ticker, years, user_agent=...) since
    the NSE build_real_dataset.py mirrors it.

    Returns (income_rows, balance_rows, cf_rows) -- each a list of
    dicts, one per fiscal year that had usable data.
    """
    years = years or YEARS
    client = SecEdgarClient(user_agent=user_agent or "FROS Project fros@example.com")

    income_rows, balance_rows, cf_rows = [], [], []
    for year in years:
        print(f"Fetching {ticker} FY{year}...")
        raw = client.get_annual_statement(ticker, year)
        inc, bal, cf = derive_row(ticker, year, raw)
        if inc is None:
            # Note: banks (e.g. JPM, GS) don't tag "Revenue" the way
            # non-financial companies do -- they report interest
            # income/expense as separate primary line items instead.
            # A skip here for a bank is expected, not a bug; a skip
            # for a non-financial company is worth investigating.
            print(f"  Skipped {ticker} FY{year}: no revenue data returned")
            continue
        income_rows.append(inc)
        balance_rows.append(bal)
        cf_rows.append(cf)

    return income_rows, balance_rows, cf_rows


def write_csvs(ticker: str, income_rows, balance_rows, cf_rows):
    """Optional audit trail -- writes the same CSVs the old universe-wide
    script produced, now scoped to one ticker's rows."""
    out_dir = Path(__file__).resolve().parents[3] / "data" / "sec_real"
    out_dir.mkdir(parents=True, exist_ok=True)

    for name, rows in [("income_statement.csv", income_rows),
                        ("balance_sheet.csv", balance_rows),
                        ("cash_flow.csv", cf_rows)]:
        if not rows:
            continue
        path = out_dir / name
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        print(f"Wrote {len(rows)} rows -> {path}")


def main():
    ticker = (sys.argv[1] if len(sys.argv) > 1 else input("Enter ticker (e.g. AAPL): ")).strip().upper()
    user_agent = input("Enter a User-Agent (Name email@example.com): ").strip()
    income_rows, balance_rows, cf_rows = build_rows_for_ticker(ticker, user_agent=user_agent)
    write_csvs(ticker, income_rows, balance_rows, cf_rows)


if __name__ == "__main__":
    main()
