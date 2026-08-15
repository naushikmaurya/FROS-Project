"""
Shared fixtures for the FROS test suite.

Adds the source folders to sys.path so tests can `import ratio_engine`
and `import sec_edgar_client` directly, regardless of which directory
pytest is invoked from (these modules live in python/analytics/ and
python/data_sources/sec/ respectively, not in a proper installed
package -- matching how the rest of this project's scripts import
each other via sys.path.insert, e.g. report_generator.py importing
comparison_engine.py).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python" / "analytics"))
sys.path.insert(0, str(ROOT / "python" / "data_sources" / "sec"))

import pandas as pd
import pytest


@pytest.fixture
def two_company_two_year_income():
    """
    Two companies, two fiscal years each -- a normal case where YoY
    growth IS computable (2022 has a 2021 to compare against), used as
    the baseline "nothing should be NaN here" regression fixture.
    """
    return pd.DataFrame([
        {"company_id": 1, "fiscal_year": 2021, "revenue": 365_000_000_000, "gross_profit": 152_000_000_000,
         "operating_income": 108_000_000_000, "net_income": 95_000_000_000, "cost_of_revenue": 213_000_000_000,
         "interest_expense": 2_600_000_000, "eps_diluted": 5.6, "shares_diluted": 16_800_000_000},
        {"company_id": 1, "fiscal_year": 2022, "revenue": 394_000_000_000, "gross_profit": 170_000_000_000,
         "operating_income": 119_000_000_000, "net_income": 99_800_000_000, "cost_of_revenue": 224_000_000_000,
         "interest_expense": 2_900_000_000, "eps_diluted": 6.15, "shares_diluted": 16_200_000_000},
        {"company_id": 2, "fiscal_year": 2021, "revenue": 168_000_000_000, "gross_profit": 115_000_000_000,
         "operating_income": 70_000_000_000, "net_income": 61_000_000_000, "cost_of_revenue": 53_000_000_000,
         "interest_expense": 2_300_000_000, "eps_diluted": 8.05, "shares_diluted": 7_550_000_000},
        {"company_id": 2, "fiscal_year": 2022, "revenue": 198_000_000_000, "gross_profit": 135_000_000_000,
         "operating_income": 83_000_000_000, "net_income": 72_700_000_000, "cost_of_revenue": 63_000_000_000,
         "interest_expense": 2_400_000_000, "eps_diluted": 9.65, "shares_diluted": 7_500_000_000},
    ])


@pytest.fixture
def two_company_two_year_balance():
    return pd.DataFrame([
        {"company_id": 1, "fiscal_year": 2021, "total_assets": 351_000_000_000, "total_equity": 63_000_000_000,
         "total_current_assets": 134_000_000_000, "total_current_liabilities": 125_000_000_000,
         "inventory": 6_600_000_000, "short_term_debt": 9_000_000_000, "long_term_debt": 109_000_000_000},
        {"company_id": 1, "fiscal_year": 2022, "total_assets": 352_000_000_000, "total_equity": 50_700_000_000,
         "total_current_assets": 135_000_000_000, "total_current_liabilities": 154_000_000_000,
         "inventory": 4_900_000_000, "short_term_debt": 21_000_000_000, "long_term_debt": 99_000_000_000},
        {"company_id": 2, "fiscal_year": 2021, "total_assets": 333_000_000_000, "total_equity": 141_000_000_000,
         "total_current_assets": 184_000_000_000, "total_current_liabilities": 88_000_000_000,
         "inventory": 2_500_000_000, "short_term_debt": 8_000_000_000, "long_term_debt": 50_000_000_000},
        {"company_id": 2, "fiscal_year": 2022, "total_assets": 365_000_000_000, "total_equity": 166_500_000_000,
         "total_current_assets": 169_000_000_000, "total_current_liabilities": 96_000_000_000,
         "inventory": 3_700_000_000, "short_term_debt": 3_000_000_000, "long_term_debt": 47_000_000_000},
    ])


@pytest.fixture
def two_company_two_year_cashflow():
    return pd.DataFrame([
        {"company_id": 1, "fiscal_year": 2021, "free_cash_flow": 93_000_000_000},
        {"company_id": 1, "fiscal_year": 2022, "free_cash_flow": 111_000_000_000},
        {"company_id": 2, "fiscal_year": 2021, "free_cash_flow": 56_000_000_000},
        {"company_id": 2, "fiscal_year": 2022, "free_cash_flow": 65_000_000_000},
    ])


@pytest.fixture
def two_company_two_year_prices():
    return pd.DataFrame([
        {"company_id": 1, "price_date": pd.Timestamp("2021-12-31"), "close_price": 177.6},
        {"company_id": 1, "price_date": pd.Timestamp("2022-12-30"), "close_price": 129.9},
        {"company_id": 2, "price_date": pd.Timestamp("2021-12-31"), "close_price": 336.3},
        {"company_id": 2, "price_date": pd.Timestamp("2022-12-30"), "close_price": 239.8},
    ])


@pytest.fixture
def two_companies():
    return pd.DataFrame([
        {"company_id": 1, "ticker": "AAPL", "sector": "Technology"},
        {"company_id": 2, "ticker": "MSFT", "sector": "Technology"},
    ])


@pytest.fixture
def first_year_only_income():
    """
    Both companies' FIRST (and only) fiscal year in the dataset -- the
    exact scenario that triggers the NaN-propagation health-score bug:
    revenue_growth_yoy is unavoidably NaN for everyone (no prior year
    exists to compare against). This mirrors build_real_dataset.py's
    real YEARS list, where 2021 is the first loaded year for every
    company.
    """
    return pd.DataFrame([
        {"company_id": 1, "fiscal_year": 2021, "revenue": 365_000_000_000, "gross_profit": 152_000_000_000,
         "operating_income": 108_000_000_000, "net_income": 95_000_000_000, "cost_of_revenue": 213_000_000_000,
         "interest_expense": 2_600_000_000, "eps_diluted": 5.6, "shares_diluted": 16_800_000_000},
        {"company_id": 2, "fiscal_year": 2021, "revenue": 168_000_000_000, "gross_profit": 115_000_000_000,
         "operating_income": 70_000_000_000, "net_income": 61_000_000_000, "cost_of_revenue": 53_000_000_000,
         "interest_expense": 2_300_000_000, "eps_diluted": 8.05, "shares_diluted": 7_550_000_000},
    ])


@pytest.fixture
def first_year_only_balance():
    return pd.DataFrame([
        {"company_id": 1, "fiscal_year": 2021, "total_assets": 351_000_000_000, "total_equity": 63_000_000_000,
         "total_current_assets": 134_000_000_000, "total_current_liabilities": 125_000_000_000,
         "inventory": 6_600_000_000, "short_term_debt": 9_000_000_000, "long_term_debt": 109_000_000_000},
        {"company_id": 2, "fiscal_year": 2021, "total_assets": 333_000_000_000, "total_equity": 141_000_000_000,
         "total_current_assets": 184_000_000_000, "total_current_liabilities": 88_000_000_000,
         "inventory": 2_500_000_000, "short_term_debt": 8_000_000_000, "long_term_debt": 50_000_000_000},
    ])


@pytest.fixture
def first_year_only_cashflow():
    return pd.DataFrame([
        {"company_id": 1, "fiscal_year": 2021, "free_cash_flow": 93_000_000_000},
        {"company_id": 2, "fiscal_year": 2021, "free_cash_flow": 56_000_000_000},
    ])


@pytest.fixture
def first_year_only_prices():
    return pd.DataFrame([
        {"company_id": 1, "price_date": pd.Timestamp("2021-12-31"), "close_price": 177.6},
        {"company_id": 2, "price_date": pd.Timestamp("2021-12-31"), "close_price": 336.3},
    ])
