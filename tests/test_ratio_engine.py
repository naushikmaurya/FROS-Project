"""
Tests for python/analytics/ratio_engine.py.

Covers the ratio formulas themselves (compute_ratios) and the
composite health score (compute_health_score) -- including a direct
regression test for the NaN-propagation bug found and fixed during
project review: a company's health score was silently going to NaN
("Poor") whenever a single sub-metric was missing (unavoidable in a
dataset's first year, or whenever interest_expense is zero), even if
every other pillar showed a genuinely strong company.
"""
import numpy as np
import pandas as pd
import pytest

import ratio_engine


# ---------------------------------------------------------------------
# compute_ratios: formula correctness
# ---------------------------------------------------------------------

class TestComputeRatios:
    def test_gross_margin_is_gross_profit_over_revenue(
        self, two_companies, two_company_two_year_income, two_company_two_year_balance,
        two_company_two_year_cashflow, two_company_two_year_prices,
    ):
        ratios = ratio_engine.compute_ratios(
            two_companies, two_company_two_year_income, two_company_two_year_balance,
            two_company_two_year_cashflow, two_company_two_year_prices,
        )
        row = ratios[(ratios.company_id == 1) & (ratios.fiscal_year == 2022)].iloc[0]
        expected = 170_000_000_000 / 394_000_000_000
        assert row.gross_margin == pytest.approx(expected)

    def test_roe_is_net_income_over_equity(
        self, two_companies, two_company_two_year_income, two_company_two_year_balance,
        two_company_two_year_cashflow, two_company_two_year_prices,
    ):
        ratios = ratio_engine.compute_ratios(
            two_companies, two_company_two_year_income, two_company_two_year_balance,
            two_company_two_year_cashflow, two_company_two_year_prices,
        )
        row = ratios[(ratios.company_id == 1) & (ratios.fiscal_year == 2022)].iloc[0]
        expected = 99_800_000_000 / 50_700_000_000
        assert row.roe == pytest.approx(expected)

    def test_current_ratio_is_current_assets_over_current_liabilities(
        self, two_companies, two_company_two_year_income, two_company_two_year_balance,
        two_company_two_year_cashflow, two_company_two_year_prices,
    ):
        ratios = ratio_engine.compute_ratios(
            two_companies, two_company_two_year_income, two_company_two_year_balance,
            two_company_two_year_cashflow, two_company_two_year_prices,
        )
        row = ratios[(ratios.company_id == 1) & (ratios.fiscal_year == 2022)].iloc[0]
        expected = 135_000_000_000 / 154_000_000_000
        assert row.current_ratio == pytest.approx(expected)

    def test_revenue_growth_yoy_computed_correctly_when_prior_year_exists(
        self, two_companies, two_company_two_year_income, two_company_two_year_balance,
        two_company_two_year_cashflow, two_company_two_year_prices,
    ):
        ratios = ratio_engine.compute_ratios(
            two_companies, two_company_two_year_income, two_company_two_year_balance,
            two_company_two_year_cashflow, two_company_two_year_prices,
        )
        row = ratios[(ratios.company_id == 1) & (ratios.fiscal_year == 2022)].iloc[0]
        expected = (394_000_000_000 - 365_000_000_000) / 365_000_000_000
        assert row.revenue_growth_yoy == pytest.approx(expected)

    def test_revenue_growth_yoy_is_nan_for_a_companys_first_year(
        self, two_companies, first_year_only_income, first_year_only_balance,
        first_year_only_cashflow, first_year_only_prices,
    ):
        """There's no prior year to compare against -- NaN is the
        correct, honest answer here, not an error."""
        ratios = ratio_engine.compute_ratios(
            two_companies, first_year_only_income, first_year_only_balance,
            first_year_only_cashflow, first_year_only_prices,
        )
        row = ratios[(ratios.company_id == 1) & (ratios.fiscal_year == 2021)].iloc[0]
        assert pd.isna(row.revenue_growth_yoy)

    def test_interest_coverage_does_not_crash_on_zero_interest_expense(
        self, two_companies, two_company_two_year_balance, two_company_two_year_cashflow,
        two_company_two_year_prices,
    ):
        """A company with zero interest expense (no debt, or debt with
        no interest this year) must produce NaN, not raise
        ZeroDivisionError / crash the whole pipeline."""
        income = pd.DataFrame([
            {"company_id": 1, "fiscal_year": 2021, "revenue": 365_000_000_000, "gross_profit": 152_000_000_000,
             "operating_income": 108_000_000_000, "net_income": 95_000_000_000, "cost_of_revenue": 213_000_000_000,
             "interest_expense": 0, "eps_diluted": 5.6, "shares_diluted": 16_800_000_000},
            {"company_id": 1, "fiscal_year": 2022, "revenue": 394_000_000_000, "gross_profit": 170_000_000_000,
             "operating_income": 119_000_000_000, "net_income": 99_800_000_000, "cost_of_revenue": 224_000_000_000,
             "interest_expense": 0, "eps_diluted": 6.15, "shares_diluted": 16_200_000_000},
        ])
        balance = two_company_two_year_balance[two_company_two_year_balance.company_id == 1]
        cashflow = two_company_two_year_cashflow[two_company_two_year_cashflow.company_id == 1]
        prices = two_company_two_year_prices[two_company_two_year_prices.company_id == 1]
        companies = pd.DataFrame([{"company_id": 1, "ticker": "AAPL", "sector": "Technology"}])

        ratios = ratio_engine.compute_ratios(companies, income, balance, cashflow, prices)
        row = ratios[ratios.fiscal_year == 2022].iloc[0]
        assert pd.isna(row.interest_coverage)


# ---------------------------------------------------------------------
# compute_health_score: the NaN-propagation regression tests
# ---------------------------------------------------------------------

class TestComputeHealthScore:
    def test_missing_growth_does_not_null_the_entire_score(
        self, two_companies, first_year_only_income, first_year_only_balance,
        first_year_only_cashflow, first_year_only_prices,
    ):
        """
        THE BUG: in the earliest fiscal year of any dataset, every
        company's revenue_growth_yoy is unavoidably NaN (no prior year
        exists). The original implementation combined the four pillars
        with plain arithmetic (profitability*0.35 + liquidity*0.20 +
        leverage*0.25 + growth*0.20), so one NaN component nulled the
        ENTIRE composite score -- silently defaulting genuinely strong
        companies to overall_score=NaN, rating="Poor".

        This test reproduces that exact scenario and asserts the score
        is still computed from the three available pillars.
        """
        ratios = ratio_engine.compute_ratios(
            two_companies, first_year_only_income, first_year_only_balance,
            first_year_only_cashflow, first_year_only_prices,
        )
        health = ratio_engine.compute_health_score(ratios, two_companies)
        row = health[health.company_id == 1].iloc[0]

        assert row.growth_score is None, (
            "growth_score should still correctly be None -- there's genuinely "
            "no prior year to compute it from. This is NOT what we're fixing."
        )
        assert row.overall_score is not None, (
            "BUG REGRESSION: overall_score went back to None/NaN just because "
            "growth_score was None. It should be computed from the other three "
            "pillars instead."
        )
        assert row.rating != "Poor", (
            f"BUG REGRESSION: a company with strong profitability/liquidity/leverage "
            f"is being misrated '{row.rating}' purely because growth data doesn't exist yet."
        )

    def test_normal_multi_year_case_still_populates_growth(
        self, two_companies, two_company_two_year_income, two_company_two_year_balance,
        two_company_two_year_cashflow, two_company_two_year_prices,
    ):
        """Regression check: the fix must not break the normal case
        where a prior year DOES exist and growth is genuinely computable."""
        ratios = ratio_engine.compute_ratios(
            two_companies, two_company_two_year_income, two_company_two_year_balance,
            two_company_two_year_cashflow, two_company_two_year_prices,
        )
        health = ratio_engine.compute_health_score(ratios, two_companies)
        row_2022 = health[(health.company_id == 1) & (health.fiscal_year == 2022)].iloc[0]

        assert row_2022.growth_score is not None
        assert row_2022.overall_score is not None

    def test_true_all_missing_case_reports_insufficient_data_not_poor(self, two_companies):
        """
        The one case that SHOULD still fail to produce a score: a
        company with literally every ratio missing. This must report
        "Insufficient Data" (honest) rather than "Poor" (misleading --
        implies we evaluated the company and found it weak, when we
        didn't evaluate it at all).
        """
        empty_ratios = pd.DataFrame([{
            "company_id": 99, "fiscal_year": 2021,
            "net_margin": np.nan, "roe": np.nan, "roa": np.nan,
            "current_ratio": np.nan, "quick_ratio": np.nan,
            "debt_to_equity": np.nan, "interest_coverage": np.nan,
            "revenue_growth_yoy": np.nan,
        }])
        health = ratio_engine.compute_health_score(empty_ratios, two_companies)
        row = health.iloc[0]

        assert row.overall_score is None
        assert row.rating == "Insufficient Data"

    def test_rating_bands_are_internally_consistent(
        self, two_companies, two_company_two_year_income, two_company_two_year_balance,
        two_company_two_year_cashflow, two_company_two_year_prices,
    ):
        """Every rating produced should be one of the defined bands --
        catches typos/off-by-one errors in the threshold logic."""
        ratios = ratio_engine.compute_ratios(
            two_companies, two_company_two_year_income, two_company_two_year_balance,
            two_company_two_year_cashflow, two_company_two_year_prices,
        )
        health = ratio_engine.compute_health_score(ratios, two_companies)
        valid_ratings = {"Excellent", "Strong", "Average", "Weak", "Poor", "Insufficient Data"}
        assert set(health.rating.unique()).issubset(valid_ratings)
