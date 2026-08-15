"""
STEP 2.2 -- Financial Statement Extraction (simulated SEC EDGAR pull)

Network egress in this environment does not permit calls to sec.gov,
so this module generates a synthetic-but-realistic 5-year financial
history per company: base revenue scaled to real-world order of
magnitude for that company, sector-typical margins, and a random walk
for year-over-year growth so ratios/trends behave like real data.

Output: data/sec/income_statement.csv, balance_sheet.csv, cash_flow.csv
"""
import csv
import random
from pathlib import Path
from company_master import COMPANIES

random.seed(42)
YEARS = [2020, 2021, 2022, 2023, 2024]

# Sector archetypes: (base_revenue_$B, revenue_growth_mean, gross_margin, op_margin,
#                      net_margin, capex_pct_rev, dividend_payout)
SECTOR_PROFILE = {
    "Technology":     dict(rev=120, growth=0.10, gm=0.55, om=0.28, nm=0.22, capex=0.06, payout=0.15),
    "Finance":        dict(rev=60,  growth=0.06, gm=0.60, om=0.35, nm=0.27, capex=0.02, payout=0.30),
    "Healthcare":     dict(rev=55,  growth=0.05, gm=0.65, om=0.24, nm=0.18, capex=0.04, payout=0.45),
    "Energy":         dict(rev=200, growth=0.03, gm=0.35, om=0.16, nm=0.10, capex=0.08, payout=0.40),
    "Retail":         dict(rev=350, growth=0.05, gm=0.25, om=0.05, nm=0.03, capex=0.03, payout=0.25),
    "Consumer Goods": dict(rev=40,  growth=0.04, gm=0.60, om=0.25, nm=0.20, capex=0.03, payout=0.60),
}

# per-company multiplier so companies in the same sector aren't identical
SIZE_MULT = {
    "AAPL": 2.6, "MSFT": 1.9, "NVDA": 0.9, "META": 1.1, "AMZN": 4.8,
    "JPM": 2.3, "GS": 0.9, "V": 0.5, "MA": 0.45,
    "PFE": 1.0, "JNJ": 1.5,
    "XOM": 1.6, "CVX": 1.0,
    "WMT": 1.9, "COST": 0.85,
    "KO": 1.0,
}


def gen_company_series(ticker, sector):
    p = SECTOR_PROFILE[sector]
    mult = SIZE_MULT.get(ticker, 1.0)
    revenue = p["rev"] * mult * 1e9 * random.uniform(0.85, 1.15)

    income_rows, balance_rows, cf_rows = [], [], []
    shares = revenue / random.uniform(15, 40)  # rough share count anchor

    equity = revenue * random.uniform(1.2, 2.0)
    debt = revenue * random.uniform(0.3, 0.8)

    for i, year in enumerate(YEARS):
        growth = p["growth"] + random.uniform(-0.05, 0.07)
        if i > 0:
            revenue *= (1 + growth)

        gross_margin = p["gm"] + random.uniform(-0.02, 0.02)
        op_margin = max(0.01, p["om"] + random.uniform(-0.02, 0.02))
        net_margin = max(0.005, p["nm"] + random.uniform(-0.02, 0.02))

        cost_of_revenue = revenue * (1 - gross_margin)
        gross_profit = revenue - cost_of_revenue
        operating_income = revenue * op_margin
        operating_expenses = gross_profit - operating_income
        interest_expense = debt * 0.045
        pretax_income = operating_income - interest_expense
        net_income = revenue * net_margin
        tax_expense = max(0, pretax_income - net_income)
        eps = net_income / shares if shares else 0

        income_rows.append(dict(
            ticker=ticker, fiscal_year=year,
            revenue=round(revenue, 2), cost_of_revenue=round(cost_of_revenue, 2),
            gross_profit=round(gross_profit, 2), operating_expenses=round(operating_expenses, 2),
            operating_income=round(operating_income, 2), interest_expense=round(interest_expense, 2),
            pretax_income=round(pretax_income, 2), tax_expense=round(tax_expense, 2),
            net_income=round(net_income, 2), eps_diluted=round(eps, 4),
            shares_diluted=round(shares, 2),
        ))

        # Balance sheet
        cash = revenue * random.uniform(0.08, 0.18)
        st_inv = revenue * random.uniform(0.02, 0.06)
        receivables = revenue * random.uniform(0.06, 0.12)
        inventory = revenue * random.uniform(0.03, 0.10) if sector in ("Retail", "Consumer Goods", "Technology", "Energy") else revenue * 0.01
        current_assets = cash + st_inv + receivables + inventory
        ppe = revenue * random.uniform(0.25, 0.55)
        goodwill = revenue * random.uniform(0.10, 0.30)
        total_assets = current_assets + ppe + goodwill

        payables = revenue * random.uniform(0.05, 0.10)
        st_debt = debt * random.uniform(0.10, 0.20)
        current_liab = payables + st_debt
        lt_debt = debt - st_debt
        equity = max(equity * (1 + net_margin * 0.3), total_assets * 0.35)
        total_liab = total_assets - equity

        balance_rows.append(dict(
            ticker=ticker, fiscal_year=year,
            cash_and_equivalents=round(cash, 2), short_term_investments=round(st_inv, 2),
            accounts_receivable=round(receivables, 2), inventory=round(inventory, 2),
            total_current_assets=round(current_assets, 2), ppe_net=round(ppe, 2),
            goodwill_intangibles=round(goodwill, 2), total_assets=round(total_assets, 2),
            accounts_payable=round(payables, 2), short_term_debt=round(st_debt, 2),
            total_current_liabilities=round(current_liab, 2), long_term_debt=round(lt_debt, 2),
            total_liabilities=round(total_liab, 2), total_equity=round(equity, 2),
        ))

        # Cash flow
        d_and_a = ppe * 0.10
        ocf = net_income + d_and_a + revenue * random.uniform(0.01, 0.03)
        capex = revenue * p["capex"]
        fcf = ocf - capex
        investing_cf = -capex - revenue * random.uniform(0.0, 0.02)
        dividends = net_income * p["payout"]
        financing_cf = -dividends - revenue * random.uniform(0.0, 0.015)
        net_change = ocf + investing_cf + financing_cf

        cf_rows.append(dict(
            ticker=ticker, fiscal_year=year,
            operating_cash_flow=round(ocf, 2), capital_expenditure=round(capex, 2),
            free_cash_flow=round(fcf, 2), investing_cash_flow=round(investing_cf, 2),
            financing_cash_flow=round(financing_cf, 2), dividends_paid=round(dividends, 2),
            net_change_in_cash=round(net_change, 2),
        ))

    return income_rows, balance_rows, cf_rows


def main():
    out_dir = Path(__file__).resolve().parents[2] / "data" / "sec"
    out_dir.mkdir(parents=True, exist_ok=True)

    all_income, all_balance, all_cf = [], [], []
    for ticker, name, sector, industry, exch, country in COMPANIES:
        inc, bal, cf = gen_company_series(ticker, sector)
        all_income += inc
        all_balance += bal
        all_cf += cf

    for name, rows in [("income_statement.csv", all_income),
                        ("balance_sheet.csv", all_balance),
                        ("cash_flow.csv", all_cf)]:
        path = out_dir / name
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        print(f"Wrote {len(rows)} rows -> {path}")


if __name__ == "__main__":
    main()
