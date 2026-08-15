"""
STEP 3 -- Financial Analytics Engine & Ratio Calculation System

Reads statements + prices from PostgreSQL, computes profitability,
liquidity, leverage, efficiency, growth, cash-flow, and valuation
ratios per company per fiscal year, plus a composite financial health
score, and writes results back to financial_ratios / financial_health_score.
"""
import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text #type: ignore

import os
DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/fros"
)  # localhost default preserves local-dev behavior; docker-compose overrides
   # this to point at the "db" service instead, since containers can't reach
   # each other via localhost -- each has its own network namespace.
ENGINE = create_engine(DATABASE_URL)


def log(msg):
    print(f"[RATIOS] {msg}")


def load_base_tables():
    companies = pd.read_sql("SELECT * FROM companies", ENGINE)
    income = pd.read_sql("SELECT * FROM income_statement", ENGINE)
    balance = pd.read_sql("SELECT * FROM balance_sheet", ENGINE)
    cashflow = pd.read_sql("SELECT * FROM cash_flow_statement", ENGINE)
    prices = pd.read_sql("SELECT company_id, price_date, close_price FROM stock_prices", ENGINE)
    return companies, income, balance, cashflow, prices


def year_end_price(prices, company_id, year):
    """Closing price nearest to Dec 31 of the fiscal year (fallback: latest available that year)."""
    sub = prices[(prices.company_id == company_id) & (prices.price_date.dt.year == year)]
    if sub.empty:
        return np.nan
    return sub.sort_values("price_date").iloc[-1]["close_price"]


def compute_ratios(companies, income, balance, cashflow, prices):
    prices["price_date"] = pd.to_datetime(prices["price_date"])
    df = income.merge(balance, on=["company_id", "fiscal_year"], suffixes=("_inc", "_bal"))
    df = df.merge(cashflow, on=["company_id", "fiscal_year"])
    df = df.sort_values(["company_id", "fiscal_year"])

    rows = []
    for cid, g in df.groupby("company_id"):
        g = g.sort_values("fiscal_year").reset_index(drop=True)
        for i, r in g.iterrows():
            gross_margin = r.gross_profit / r.revenue
            operating_margin = r.operating_income / r.revenue
            net_margin = r.net_income / r.revenue
            roe = r.net_income / r.total_equity
            roa = r.net_income / r.total_assets
            current_ratio = r.total_current_assets / r.total_current_liabilities
            quick_ratio = (r.total_current_assets - r.inventory) / r.total_current_liabilities
            total_debt = r.short_term_debt + r.long_term_debt
            debt_to_equity = total_debt / r.total_equity
            interest_coverage = r.operating_income / r.interest_expense if r.interest_expense else np.nan
            asset_turnover = r.revenue / r.total_assets
            inventory_turnover = r.cost_of_revenue / r.inventory if r.inventory else np.nan
            fcf_margin = r.free_cash_flow / r.revenue

            if i > 0:
                prev = g.iloc[i - 1]
                revenue_growth_yoy = (r.revenue - prev.revenue) / prev.revenue
                eps_growth_yoy = (r.eps_diluted - prev.eps_diluted) / abs(prev.eps_diluted) if prev.eps_diluted else np.nan
            else:
                revenue_growth_yoy, eps_growth_yoy = np.nan, np.nan

            px = year_end_price(prices, cid, r.fiscal_year)
            market_cap = px * r.shares_diluted if pd.notna(px) else np.nan
            pe_ratio = market_cap / r.net_income if pd.notna(market_cap) and r.net_income else np.nan
            ps_ratio = market_cap / r.revenue if pd.notna(market_cap) else np.nan

            rows.append(dict(
                company_id=cid, fiscal_year=r.fiscal_year,
                gross_margin=gross_margin, operating_margin=operating_margin, net_margin=net_margin,
                roe=roe, roa=roa, current_ratio=current_ratio, quick_ratio=quick_ratio,
                debt_to_equity=debt_to_equity, interest_coverage=interest_coverage,
                asset_turnover=asset_turnover, inventory_turnover=inventory_turnover,
                revenue_growth_yoy=revenue_growth_yoy, eps_growth_yoy=eps_growth_yoy,
                fcf_margin=fcf_margin, pe_ratio=pe_ratio, ps_ratio=ps_ratio,
            ))
    return pd.DataFrame(rows)


def _nan_aware_weighted_avg(component_series_and_weights):
    """
    Row-wise weighted average across (series, weight) pairs, ignoring any
    component that's NaN for that row and renormalizing the remaining
    weights -- instead of letting a single missing component null the
    whole result. Only returns NaN for a row where EVERY component is NaN.

    Root cause this fixes: revenue_growth_yoy is NaN for every company in
    the earliest fiscal year of any dataset (no prior year to compare
    against), and interest_coverage is NaN whenever interest_expense is
    zero/missing (common in real SEC filings -- confirmed on several
    companies during pipeline testing). Previously, either one alone
    silently forced the ENTIRE composite health score to NaN -> "Poor",
    even for a company with genuinely strong profitability and liquidity.
    Verified: a company scoring 83.3/50/75 on profitability/liquidity/
    leverage was landing on "Poor" purely because growth was NaN.
    """
    cols = {i: s for i, (s, _) in enumerate(component_series_and_weights)}
    df = pd.DataFrame(cols)
    weights = pd.Series({i: w for i, (_, w) in enumerate(component_series_and_weights)})
    mask = df.notna()
    weighted_sum = (df.fillna(0) * weights).sum(axis=1)
    weight_total = (mask * weights).sum(axis=1)
    result = weighted_sum / weight_total.replace(0, np.nan)  # all-NaN row -> NaN, not div-by-zero
    return result


def compute_health_score(ratios, companies):
    """
    Composite 0-100 score per company-year, blending four pillars.
    Each pillar is percentile-ranked *within the fiscal year* across all
    companies so the score reflects relative standing, not absolute magnitude.
    """
    df = ratios.copy()
    out_rows = []
    for year, g in df.groupby("fiscal_year"):
        g = g.copy()
        def pct(col, ascending=True):
            return g[col].rank(pct=True, ascending=ascending) * 100

        profitability = _nan_aware_weighted_avg([
            (pct("net_margin"), 1), (pct("roe"), 1), (pct("roa"), 1),
        ])
        liquidity = _nan_aware_weighted_avg([
            (pct("current_ratio"), 1), (pct("quick_ratio"), 1),
        ])
        # lower leverage / higher interest coverage = better
        leverage = _nan_aware_weighted_avg([
            (pct("debt_to_equity", ascending=False), 1), (pct("interest_coverage"), 1),
        ])
        growth = pct("revenue_growth_yoy")  # single component -- genuinely NaN
                                              # with no fallback when there's no prior year

        overall = _nan_aware_weighted_avg([
            (profitability, 0.35), (liquidity, 0.20), (leverage, 0.25), (growth, 0.20),
        ])

        def rating(score):
            if pd.isna(score): return "Insufficient Data"
            if score >= 80: return "Excellent"
            if score >= 60: return "Strong"
            if score >= 40: return "Average"
            if score >= 20: return "Weak"
            return "Poor"

        for idx, row in g.iterrows():
            out_rows.append(dict(
                company_id=row.company_id, fiscal_year=year,
                profitability_score=round(profitability[idx], 1) if pd.notna(profitability[idx]) else None,
                liquidity_score=round(liquidity[idx], 1) if pd.notna(liquidity[idx]) else None,
                leverage_score=round(leverage[idx], 1) if pd.notna(leverage[idx]) else None,
                growth_score=round(growth[idx], 1) if pd.notna(growth[idx]) else None,
                overall_score=round(overall[idx], 1) if pd.notna(overall[idx]) else None,
                rating=rating(overall[idx]),
            ))
    return pd.DataFrame(out_rows)


def main():
    companies, income, balance, cashflow, prices = load_base_tables()
    ratios = compute_ratios(companies, income, balance, cashflow, prices)
    health = compute_health_score(ratios, companies)

    with ENGINE.connect() as conn:
        conn.execute(text("TRUNCATE TABLE financial_health_score, financial_ratios RESTART IDENTITY"))
        conn.commit()

    ratios.replace([np.inf, -np.inf], np.nan).to_sql("financial_ratios", ENGINE, if_exists="append", index=False)
    log(f"Wrote {len(ratios)} rows -> financial_ratios")

    health.to_sql("financial_health_score", ENGINE, if_exists="append", index=False)
    log(f"Wrote {len(health)} rows -> financial_health_score")


if __name__ == "__main__":
    main()
