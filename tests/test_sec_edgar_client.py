"""
Tests for python/data_sources/sec/sec_edgar_client.py.

These test the extraction logic in isolation from the network: every
test monkeypatches SecEdgarClient._get to return a fixed fake
companyfacts payload instead of calling data.sec.gov, so the suite
runs offline and deterministically. Each test reproduces a SPECIFIC
real failure found while building this project against actual SEC
data -- see the comment on each test for the concrete company/figure
that surfaced the bug.
"""
import pytest

from sec_edgar_client import SecEdgarClient, _is_annual_duration, TAG_FALLBACKS


@pytest.fixture
def client():
    return SecEdgarClient(user_agent="Test Suite test@example.com")


def _fake_get_returning(payload):
    """Returns a stand-in for SecEdgarClient._get that ignores the URL
    and always returns the given fake companyfacts payload."""
    def _get(url):
        return payload
    return _get


# ---------------------------------------------------------------------
# Duration filter: rejecting quarterly facts mislabeled as annual
# ---------------------------------------------------------------------

class TestDurationFilter:
    def test_rejects_a_quarterly_duration_fact(self):
        """
        Real bug: Apple's FY2018 Revenue came back as $62.9B (Apple's
        actual Q4 FY2018 QUARTERLY revenue) instead of the true annual
        $265.6B. Root cause: SEC's form/fp/fy fields describe the
        FILING, not each individual fact inside it -- a 10-K can embed
        an unaudited quarterly figure under the same tag, and it still
        inherits form="10-K", fp="FY" from the parent filing even
        though its real date span is ~3 months.
        """
        quarterly_fact = {
            "form": "10-K", "fp": "FY", "fy": 2018, "val": 62_900_000_000,
            "start": "2018-06-30", "end": "2018-09-28", "filed": "2018-11-05",
        }
        assert _is_annual_duration(quarterly_fact) is False

    def test_accepts_a_true_annual_duration_fact(self):
        annual_fact = {
            "form": "10-K", "fp": "FY", "fy": 2018, "val": 265_595_000_000,
            "start": "2017-09-30", "end": "2018-09-28", "filed": "2018-11-05",
        }
        assert _is_annual_duration(annual_fact) is True

    def test_accepts_53_week_fiscal_years(self):
        """371-day fiscal years (52/53-week retail calendars) must not
        be rejected as 'too long to be annual'."""
        fact_53_weeks = {"start": "2020-12-27", "end": "2022-01-01"}  # 371 days
        assert _is_annual_duration(fact_53_weeks) is True

    def test_instant_facts_have_no_duration_to_check(self):
        """Balance sheet items (Assets, Equity, etc.) are instant
        facts -- no 'start' key at all. These must always pass through,
        since there's no duration to reject them on."""
        instant_fact = {"form": "10-K", "fp": "FY", "fy": 2018, "val": 365_725_000_000, "end": "2018-09-28"}
        assert _is_annual_duration(instant_fact) is True

    def test_end_to_end_via_get_annual_value(self, client, monkeypatch):
        """Full integration of the duration filter through the public
        get_annual_value() API, with both the true annual fact and the
        leaking quarterly fact present under the same tag/fiscal year."""
        fake_facts = {"facts": {"us-gaap": {
            "Revenues": {"units": {"USD": [
                {"form": "10-K", "fp": "FY", "fy": 2018, "val": 265_595_000_000,
                 "start": "2017-09-30", "end": "2018-09-28", "filed": "2018-11-05"},
                {"form": "10-K", "fp": "FY", "fy": 2018, "val": 62_900_000_000,
                 "start": "2018-06-30", "end": "2018-09-28", "filed": "2018-11-05"},
            ]}},
        }}}
        monkeypatch.setattr(client, "_get", _fake_get_returning(fake_facts))
        assert client.get_annual_value("AAPL", "revenue", 2018) == 265_595_000_000


# ---------------------------------------------------------------------
# Tag merge: filling gap years from a DIFFERENT candidate tag
# ---------------------------------------------------------------------

class TestTagMerge:
    def test_fills_a_gap_year_from_a_different_tag(self, client, monkeypatch):
        """
        Real bug: NVIDIA's Revenue was missing for fy=2019/2020/2021
        while Gross Profit (a different tag) was present for those same
        years -- an impossible combination that revealed the original
        extractor committed entirely to the FIRST candidate tag with
        ANY data, silently dropping every year only covered by a later
        tag in the priority list. NVIDIA tags Revenue under "Revenues"
        for some fiscal years and under
        "RevenueFromContractWithCustomerExcludingAssessedTax" for
        others -- this reproduces that exact split.
        """
        fake_facts = {"facts": {"us-gaap": {
            "Revenues": {"units": {"USD": [
                {"form": "10-K", "fp": "FY", "fy": 2018, "val": 9_714_000_000,
                 "start": "2018-01-29", "end": "2019-01-27", "filed": "2019-03-01"},
                # fy=2021 intentionally absent from this tag
            ]}},
            "RevenueFromContractWithCustomerExcludingAssessedTax": {"units": {"USD": [
                {"form": "10-K", "fp": "FY", "fy": 2021, "val": 16_675_000_000,
                 "start": "2020-01-27", "end": "2021-01-31", "filed": "2021-03-01"},
            ]}},
        }}}
        monkeypatch.setattr(client, "_get", _fake_get_returning(fake_facts))

        assert client.get_annual_value("NVDA", "revenue", 2018) == 9_714_000_000
        assert client.get_annual_value("NVDA", "revenue", 2021) == 16_675_000_000, (
            "BUG REGRESSION: gap year not filled from the second candidate tag"
        )

    def test_earlier_tag_in_priority_order_wins_when_both_have_data(self, client, monkeypatch):
        """When two candidate tags both report a value for the same
        year, the one listed FIRST in TAG_FALLBACKS should win.
        RevenueFromContractWithCustomerExcludingAssessedTax is
        deliberately listed before Revenues (see sec_edgar_client.py) --
        it's the modern ASC-606-era tag, preferred when both exist."""
        fake_facts = {"facts": {"us-gaap": {
            "Revenues": {"units": {"USD": [
                {"form": "10-K", "fp": "FY", "fy": 2020, "val": 111_111,
                 "start": "2019-01-01", "end": "2019-12-31", "filed": "2020-02-01"},
            ]}},
            "RevenueFromContractWithCustomerExcludingAssessedTax": {"units": {"USD": [
                {"form": "10-K", "fp": "FY", "fy": 2020, "val": 999_999,
                 "start": "2019-01-01", "end": "2019-12-31", "filed": "2020-02-01"},
            ]}},
        }}}
        monkeypatch.setattr(client, "_get", _fake_get_returning(fake_facts))
        assert TAG_FALLBACKS["revenue"].index("RevenueFromContractWithCustomerExcludingAssessedTax") < \
            TAG_FALLBACKS["revenue"].index("Revenues")
        # "AAPL" is in the hardcoded TICKER_TO_CIK map -- these tests are
        # about tag-priority extraction, not CIK resolution, so use a
        # mapped ticker to avoid exercising that unrelated code path.
        assert client.get_annual_value("AAPL", "revenue", 2020) == 999_999


# ---------------------------------------------------------------------
# Restatements: most recently FILED value wins, not list order
# ---------------------------------------------------------------------

class TestRestatements:
    def test_most_recently_filed_value_wins_for_a_restated_year(self, client, monkeypatch):
        """
        Real bug: when SEC data has multiple values for the same fiscal
        year (a later 10-K restating a prior year's figure), the
        original code kept whichever value happened to appear last in
        an UNSORTED list -- not necessarily the most recently filed
        one. This caused Assets != Liabilities + Equity for years with
        a restatement. Fix: sort by 'filed' date before folding into
        the fiscal-year dict.
        """
        fake_facts = {"facts": {"us-gaap": {
            "Assets": {"units": {"USD": [
                {"form": "10-K", "fp": "FY", "fy": 2023, "val": 44_500_000_000,
                 "end": "2023-12-31", "filed": "2025-01-20"},  # restated, filed LATER
                {"form": "10-K", "fp": "FY", "fy": 2023, "val": 44_000_000_000,
                 "end": "2023-12-31", "filed": "2024-01-20"},  # original, filed earlier
                # deliberately listed out of chronological order
            ]}},
        }}}
        monkeypatch.setattr(client, "_get", _fake_get_returning(fake_facts))
        assert client.get_annual_value("AAPL", "total_assets", 2023) == 44_500_000_000


# ---------------------------------------------------------------------
# Equity: noncontrolling-interest-inclusive tag must be preferred
# ---------------------------------------------------------------------

class TestNciEquity:
    def test_nci_inclusive_equity_preferred_over_parent_only(self, client, monkeypatch):
        """
        Real bug: Tesla's balance sheet failed Assets = Liabilities +
        Equity by a small, consistent percentage every single year --
        the signature of a systematic identity mismatch, not noisy
        data. Root cause: StockholdersEquity (parent-only) was
        preferred over the NCI-inclusive tag, but the accounting
        identity only holds with TOTAL equity (including minority
        interests in subsidiaries/JVs).
        """
        fake_facts = {"facts": {"us-gaap": {
            "StockholdersEquity": {"units": {"USD": [
                {"form": "10-K", "fp": "FY", "fy": 2021, "val": 30_189_000_000, "end": "2021-12-31", "filed": "2022-01-25"},
            ]}},
            "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest": {"units": {"USD": [
                {"form": "10-K", "fp": "FY", "fy": 2021, "val": 31_583_000_000, "end": "2021-12-31", "filed": "2022-01-25"},
            ]}},
            "Assets": {"units": {"USD": [
                {"form": "10-K", "fp": "FY", "fy": 2021, "val": 62_131_000_000, "end": "2021-12-31", "filed": "2022-01-25"},
            ]}},
            "Liabilities": {"units": {"USD": [
                {"form": "10-K", "fp": "FY", "fy": 2021, "val": 30_548_000_000, "end": "2021-12-31", "filed": "2022-01-25"},
            ]}},
        }}}
        monkeypatch.setattr(client, "_get", _fake_get_returning(fake_facts))

        # Using "AAPL" (a mapped ticker) here since this test is about
        # equity-tag priority, not CIK resolution -- Tesla itself isn't
        # part of this project's 16-company universe (company_master.py).
        equity = client.get_annual_value("AAPL", "total_equity", 2021)
        assets = client.get_annual_value("AAPL", "total_assets", 2021)
        liabilities = client.get_annual_value("AAPL", "total_liabilities", 2021)

        assert equity == 31_583_000_000, "BUG REGRESSION: parent-only equity preferred over NCI-inclusive"
        assert assets == liabilities + equity, "accounting identity should hold with NCI-inclusive equity"

    def test_falls_back_to_parent_only_equity_when_no_nci_tag_exists(self, client, monkeypatch):
        """A company with no noncontrolling interest at all won't have
        the NCI-inclusive tag reported -- must still fall through to
        parent-only StockholdersEquity rather than returning nothing."""
        fake_facts = {"facts": {"us-gaap": {
            "StockholdersEquity": {"units": {"USD": [
                {"form": "10-K", "fp": "FY", "fy": 2012, "val": 124_700_000, "end": "2012-12-31", "filed": "2013-02-01"},
            ]}},
        }}}
        monkeypatch.setattr(client, "_get", _fake_get_returning(fake_facts))
        assert client.get_annual_value("AAPL", "total_equity", 2012) == 124_700_000


# ---------------------------------------------------------------------
# Caching: one companyfacts fetch per company, however many
# fields/years are requested
# ---------------------------------------------------------------------

class TestCaching:
    def test_companyfacts_fetched_only_once_per_ticker(self, client, monkeypatch):
        """The original per-tag-per-year design made ~20+ requests per
        company-year. Confirms the whole company statement (many
        fields) costs exactly one network call, not one per field."""
        call_count = {"n": 0}
        fake_facts = {"facts": {"us-gaap": {
            "Revenues": {"units": {"USD": [
                {"form": "10-K", "fp": "FY", "fy": 2021, "val": 1, "start": "2020-01-01", "end": "2021-01-01", "filed": "2021-02-01"},
            ]}},
        }}}

        def counting_get(url):
            call_count["n"] += 1
            return fake_facts
        monkeypatch.setattr(client, "_get", counting_get)

        client.get_annual_statement("AAPL", 2021)  # requests every field in TAG_FALLBACKS
        assert call_count["n"] == 1


# ---------------------------------------------------------------------
# Dynamic CIK resolution for tickers outside the hardcoded map
# ---------------------------------------------------------------------

class TestCikResolution:
    def test_falls_back_to_live_ticker_lookup_for_unmapped_ticker(self, client, monkeypatch):
        fake_ticker_file = {
            "0": {"cik_str": 1744489, "ticker": "DIS", "title": "Walt Disney Co"},
        }
        monkeypatch.setattr(client, "_get", _fake_get_returning(fake_ticker_file))
        assert client._resolve_cik("DIS") == "0001744489"

    def test_ticker_lookup_file_is_cached_across_calls(self, client, monkeypatch):
        call_count = {"n": 0}
        fake_ticker_file = {"0": {"cik_str": 1744489, "ticker": "DIS", "title": "Walt Disney Co"}}

        def counting_get(url):
            call_count["n"] += 1
            return fake_ticker_file
        monkeypatch.setattr(client, "_get", counting_get)

        client._resolve_cik("DIS")
        client._resolve_cik("DIS")
        assert call_count["n"] == 1
