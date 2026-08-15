"""
Source Dispatcher
==================
Given resolved company details (from lookup.company_lookup), decides
which extractor to run and returns a standardized (income_rows,
balance_rows, cf_rows) dataset. Nothing downstream -- the DB loader,
analytics, or dashboard -- needs to know or care where the data came
from; both extractors return rows in the exact same shape.

Loaded via importlib (not a plain `import build_real_dataset`) on
purpose: python/data_sources/sec/build_real_dataset.py and
python/data_sources/nse/build_real_dataset.py have the same filename,
and a plain sys.path-based import would silently return whichever one
Python happened to import first for both branches.
"""
import importlib.util
from pathlib import Path

_SEC_DIR = Path(__file__).resolve().parent / "sec"
_NSE_DIR = Path(__file__).resolve().parent / "nse"


def _load_module(path: Path, unique_name: str):
    spec = importlib.util.spec_from_file_location(unique_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _attr(details, key):
    return getattr(details, key, None) if not isinstance(details, dict) else details.get(key)


def extract_financials(details, years, user_agent=None):
    """
    details: a lookup.company_lookup.CompanyDetails (or dict with the
             same keys) -- must include 'source' and 'ticker'.
    years:   list of fiscal years to pull, e.g. [2021, 2022, 2023, 2024]

    Returns (income_rows, balance_rows, cf_rows) -- same shape
    regardless of source.
    """
    source = _attr(details, "source")
    ticker = _attr(details, "ticker")

    if source == "SEC":
        mod = _load_module(_SEC_DIR / "build_real_dataset.py", "sec_build_real_dataset")
        return mod.build_rows_for_ticker(ticker, years, user_agent=user_agent)
    elif source == "NSE":
        mod = _load_module(_NSE_DIR / "build_real_dataset.py", "nse_build_real_dataset")
        return mod.build_rows_for_ticker(ticker, years)
    else:
        raise ValueError(f"Unknown data source '{source}' for {ticker}")
