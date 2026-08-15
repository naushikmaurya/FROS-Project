"""
Builds income_statement / balance_sheet / cash_flow rows for a SINGLE
NSE-listed (Indian) company, in the exact schema
data_sources/sec/build_real_dataset.py produces -- so downstream code
(db_writer, ratio_engine, comparison_engine, dashboard) doesn't need
to know or care which source a company came from.

See nse_client.py's module docstring for an important caveat: NSE has
no free structured-financials API equivalent to SEC's XBRL feed, so
get_annual_statement() currently returns empty fields. This file is
wired up end-to-end regardless, so once nse_client.get_annual_statement()
is pointed at a real data source (BSE XBRL filings, a paid vendor,
etc.), everything downstream of it works unchanged.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from nse_client import NseClient

YEARS = [2021, 2022, 2023, 2024]
ACCOUNTING_TOLERANCE = 0.02


def derive_row(ticker, year, raw):
    """Same derivation logic as the SEC extractor's derive_row -- kept
    as a near-duplicate rather than a shared import so each source's
    extractor can diverge later (e.g. Indian filings sometimes report
    consolidated vs standalone figures, which may need source-specific
    handling) without coupling the two."""
    revenue = raw["revenue"]
    cost_of_revenue = raw["cost_of_revenue"]
    if revenue is None:
        return None, None, None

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
    if total_assets and total_liabilities is not None and total_equity is not None:
        diff = abs(total_assets - (total_liabilities + total_equity))
        if diff / total_assets > ACCOUNTING_TOLERANCE:
            print(f"  WARNING {ticker} FY{year}: Assets != Liabilities+Equity "
                  f"(diff {diff/total_assets:.1%}) -- flagging, not blocking")
    elif total_assets and total_equity is not None and total_liabilities is None:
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


def build_rows_for_ticker(ticker: str, years=None, **kwargs):
    """
    Same signature shape as the SEC extractor's build_rows_for_ticker
    (dispatcher.py calls both interchangeably) -- accepts **kwargs so
    a stray user_agent= from the dispatcher doesn't break the call;
    NSE doesn't need one.
    """
    years = years or YEARS
    client = NseClient()

    income_rows, balance_rows, cf_rows = [], [], []
    for year in years:
        print(f"Fetching {ticker} FY{year} (NSE)...")
        raw = client.get_annual_statement(ticker, year)
        inc, bal, cf = derive_row(ticker, year, raw)
        if inc is None:
            print(f"  Skipped {ticker} FY{year}: no revenue data returned")
            continue
        income_rows.append(inc)
        balance_rows.append(bal)
        cf_rows.append(cf)

    return income_rows, balance_rows, cf_rows


def main():
    ticker = (sys.argv[1] if len(sys.argv) > 1 else input("Enter NSE symbol (e.g. RELIANCE): ")).strip().upper()
    income_rows, balance_rows, cf_rows = build_rows_for_ticker(ticker)
    print(f"Built {len(income_rows)} income rows, {len(balance_rows)} balance rows, "
          f"{len(cf_rows)} cash-flow rows for {ticker}.")


if __name__ == "__main__":
    main()
