"""
Ground-Truth Validation Module

Compares FROS's computed output against real, independently-sourced
SEC filing values -- not just internal consistency checks. This is
the layer that tells you "the math is right AND it matches reality,"
not just "the math is internally consistent."

Provenance of GROUND_TRUTH values below:
  - AAPL FY2024 revenue ($391,035M): verified via a LIVE fetch of
    data.sec.gov/api/xbrl/companyconcept/CIK0000320193/us-gaap/
    RevenueFromContractWithCustomerExcludingAssessedTax.json during
    this session (accession 0000320193-24-000123, filed 2024-11-01).
  - AAPL FY2024 net income, total assets, total liabilities, total
    equity: Apple's FY2024 10-K, a matter of public record, but NOT
    independently re-fetched live in this session -- these should be
    spot-checked against the filing directly (or via
    sec_edgar_client.py) before being relied on for anything other
    than demonstrating this module.
  - Historical AAPL revenue 2020-2023: public record from Apple's
    10-K filings for those years, same caveat as above.

Extend GROUND_TRUTH with more tickers/years as build_real_dataset.py
pulls more real data -- this module doesn't care where the ground
truth comes from, only that it's independently sourced.
"""
import sys
from datetime import datetime
from pathlib import Path
import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text

import os
DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/fros"
)  # localhost default preserves local-dev behavior; docker-compose overrides
   # this to point at the "db" service instead, since containers can't reach
   # each other via localhost -- each has its own network namespace.
ENGINE = create_engine(DATABASE_URL)
REPORT_PATH = Path(__file__).resolve().parents[2] / "reports" / "ground_truth_validation.md"

# metric -> tolerance for PASS (relative, except current_ratio/debt_to_equity which are absolute)
TOLERANCES = {
    "revenue":         0.005,   # 0.5%
    "net_income":      0.005,
    "total_assets":    0.005,
    "total_equity":    0.01,
    "gross_margin":    0.01,    # 1 percentage point
    "net_margin":      0.01,
    "roe":             0.02,
    "roa":             0.01,
    "current_ratio":   0.05,    # absolute
    "debt_to_equity":  0.10,    # absolute
}

GROUND_TRUTH = {
    "AAPL": {
        2024: {
            "revenue": 391_035_000_000,       # live-verified this session
            "net_income": 93_736_000_000,      # public record, Apple FY2024 10-K
            "total_assets": 364_980_000_000,
            "total_liabilities": 308_030_000_000,
            "total_equity": 56_950_000_000,
        },
        2023: {"revenue": 383_285_000_000},
        2022: {"revenue": 394_328_000_000},
        2021: {"revenue": 365_817_000_000},
        2020: {"revenue": 274_515_000_000},
    },
}


def get_fros_row(ticker, year):
    q = text("""
        SELECT i.revenue, i.net_income, b.total_assets, b.total_liabilities, b.total_equity,
               r.gross_margin, r.net_margin, r.roe, r.roa, r.current_ratio, r.debt_to_equity
        FROM companies c
        JOIN income_statement i ON i.company_id = c.company_id AND i.fiscal_year = :year
        LEFT JOIN balance_sheet b ON b.company_id = c.company_id AND b.fiscal_year = :year
        LEFT JOIN financial_ratios r ON r.company_id = c.company_id AND r.fiscal_year = :year
        WHERE c.ticker = :ticker
    """)
    df = pd.read_sql(q, ENGINE, params={"ticker": ticker, "year": year})
    return df.iloc[0] if not df.empty else None


def derive_gt_ratios(gt):
    """Fill in ratio-level ground truth from raw dollar figures where possible."""
    out = dict(gt)
    if "revenue" in gt and "net_income" in gt:
        out.setdefault("net_margin", gt["net_income"] / gt["revenue"])
    if "net_income" in gt and "total_equity" in gt:
        out.setdefault("roe", gt["net_income"] / gt["total_equity"])
    if "net_income" in gt and "total_assets" in gt:
        out.setdefault("roa", gt["net_income"] / gt["total_assets"])
    if "total_liabilities" in gt and "total_equity" in gt:
        out.setdefault("debt_to_equity", gt["total_liabilities"] / gt["total_equity"])
    return out


def build_comparison_table(ticker, year):
    gt_raw = GROUND_TRUTH.get(ticker, {}).get(year)
    if not gt_raw:
        return None
    gt = derive_gt_ratios(gt_raw)
    fros = get_fros_row(ticker, year)
    if fros is None:
        return None

    rows = []
    for metric, gt_val in gt.items():
        fros_val = fros.get(metric) if hasattr(fros, "get") else fros[metric] if metric in fros.index else None
        if fros_val is None or pd.isna(fros_val):
            rows.append(dict(metric=metric, sec_value=gt_val, fros_value=None,
                              diff_pct=None, status="N/A (not computed)"))
            continue
        fros_val = float(fros_val)
        is_pct_metric = metric in ("gross_margin", "net_margin", "roe", "roa")
        is_abs_metric = metric in ("current_ratio", "debt_to_equity")

        if is_abs_metric:
            diff = abs(fros_val - gt_val)
            tol = TOLERANCES.get(metric, 0.05)
            passed = diff <= tol
            diff_display = f"{diff:.2f}"
        elif is_pct_metric:
            diff = abs(fros_val - gt_val)
            tol = TOLERANCES.get(metric, 0.01)
            passed = diff <= tol
            diff_display = f"{diff*100:.2f}pp"
        else:
            diff = abs(fros_val - gt_val) / abs(gt_val) if gt_val else float("inf")
            tol = TOLERANCES.get(metric, 0.01)
            passed = diff <= tol
            diff_display = f"{diff*100:.2f}%"

        rows.append(dict(metric=metric, sec_value=gt_val, fros_value=fros_val,
                          diff_pct=diff, diff_display=diff_display,
                          status="PASS" if passed else "FAIL"))
    return pd.DataFrame(rows)


def compute_error_metrics(df):
    """MAPE across dollar-denominated metrics (revenue, net_income, assets, equity --
    all in the same 'relative error' space so MAPE is meaningful). RMSE is reported
    separately per metric group since mixing dollars and ratios in one RMSE isn't
    meaningful -- flagged as not applicable across groups, consistent with the request."""
    comparable = df[df.fros_value.notna()].copy()
    if comparable.empty:
        return None, None, 0.0

    dollar_metrics = comparable[comparable.metric.isin(
        ["revenue", "net_income", "total_assets", "total_liabilities", "total_equity"])]
    if not dollar_metrics.empty:
        ape = (abs(dollar_metrics.fros_value - dollar_metrics.sec_value) / abs(dollar_metrics.sec_value))
        mape = ape.mean() * 100
        rmse = np.sqrt(((dollar_metrics.fros_value - dollar_metrics.sec_value) ** 2).mean())
    else:
        mape, rmse = None, None

    n_pass = (comparable.status == "PASS").sum()
    accuracy = n_pass / len(comparable) * 100 if len(comparable) else 0.0
    return mape, rmse, accuracy


def validate_trend(ticker):
    """Checks that FROS's year-over-year revenue direction matches the real
    direction for every year we have ground truth for -- catches the failure
    mode of 'report says declining revenue but SEC shows growth'."""
    years = sorted(GROUND_TRUTH.get(ticker, {}).keys())
    if len(years) < 2:
        return None, []
    mismatches = []
    for y1, y2 in zip(years[:-1], years[1:]):
        gt1, gt2 = GROUND_TRUTH[ticker][y1].get("revenue"), GROUND_TRUTH[ticker][y2].get("revenue")
        f1, f2 = get_fros_row(ticker, y1), get_fros_row(ticker, y2)
        if gt1 is None or gt2 is None or f1 is None or f2 is None:
            continue
        gt_dir = np.sign(gt2 - gt1)
        fros_dir = np.sign(f2.revenue - f1.revenue)
        if gt_dir != fros_dir:
            mismatches.append(f"{ticker} {y1}->{y2}: SEC direction {'up' if gt_dir>0 else 'down'}, "
                               f"FROS direction {'up' if fros_dir>0 else 'down'}")
    return len(mismatches) == 0, mismatches


def write_report(all_results):
    lines = ["# FROS Ground-Truth Validation Report",
             f"\nGenerated: {datetime.now().isoformat(timespec='seconds')}\n"]

    overall_accuracies = []
    for ticker, (df, mape, rmse, accuracy, trend_ok, trend_issues) in all_results.items():
        lines.append(f"## {ticker}")
        lines.append("\n| Metric | SEC Value | FROS Value | Difference | Status |")
        lines.append("|---|---|---|---|---|")
        for _, r in df.iterrows():
            sec_str = f"{r.sec_value:,.4f}" if isinstance(r.sec_value, float) and abs(r.sec_value) < 100 else f"{r.sec_value:,.0f}"
            fros_str = "N/A" if r.fros_value is None else (f"{r.fros_value:,.4f}" if abs(r.fros_value) < 100 else f"{r.fros_value:,.0f}")
            diff_str = r.get("diff_display", "-")
            mark = {"PASS": "✅", "FAIL": "❌"}.get(r.status, "⚪")
            lines.append(f"| {r.metric} | {sec_str} | {fros_str} | {diff_str} | {mark} {r.status} |")

        lines.append(f"\n**MAPE (dollar metrics): {mape:.2f}%**" if mape is not None else "\n**MAPE: N/A**")
        lines.append(f"**RMSE (dollar metrics, $): {rmse:,.0f}**" if rmse is not None else "**RMSE: N/A**")
        lines.append(f"**Accuracy (within tolerance): {accuracy:.1f}%**")
        lines.append(f"\n**Trend validation:** {'✅ PASS' if trend_ok else '❌ FAIL' if trend_ok is not None else 'N/A (insufficient years)'}")
        for issue in trend_issues:
            lines.append(f"  - {issue}")
        lines.append("")
        overall_accuracies.append(accuracy)

    lines.append("## Overall Summary")
    lines.append("| Category | Result |")
    lines.append("|---|---|")
    if overall_accuracies:
        lines.append(f"| SEC Comparison Accuracy | {np.mean(overall_accuracies):.1f}% |")

    REPORT_PATH.parent.mkdir(exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines))


def main():
    all_results = {}
    for ticker in GROUND_TRUTH:
        for year in sorted(GROUND_TRUTH[ticker], reverse=True):
            df = build_comparison_table(ticker, year)
            if df is None or df.empty:
                continue
            mape, rmse, accuracy = compute_error_metrics(df)
            trend_ok, trend_issues = validate_trend(ticker)
            print(f"\n=== {ticker} FY{year} ===")
            print(df.to_string(index=False))
            print(f"MAPE: {mape:.2f}%" if mape is not None else "MAPE: N/A")
            print(f"Accuracy: {accuracy:.1f}%")
            all_results[f"{ticker} FY{year}"] = (df, mape, rmse, accuracy, trend_ok, trend_issues)

    if all_results:
        write_report(all_results)
        print(f"\nReport written to {REPORT_PATH}")
    else:
        print("No ground-truth data available to validate against. Extend GROUND_TRUTH first.")


if __name__ == "__main__":
    main()
