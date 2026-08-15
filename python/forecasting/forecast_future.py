"""
Forward Forecast Generator

Uses ALL available historical data (not held out, unlike backtest.py)
and, for each company+metric, the method that backtest.py found had
the lowest MAPE -- rather than picking one method for the whole
platform. Writes true future predictions (2025, 2026) to
forecast_results with actual_value left NULL, since we don't know
those yet. As real actuals become available (via the SEC ingestion
pipeline once fiscal 2025/2026 filings post), a follow-up script can
backfill actual_value and finally close the loop on these specific
predictions.

Run backtest.py first -- this script reads backtest_summary to know
which method to trust per company+metric.
"""
import sys
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text

sys.path.insert(0, str(Path(__file__).resolve().parent))
from forecast_methods import METHODS
from backtest import get_series, METRICS, ENGINE

REPORT_PATH = Path(__file__).resolve().parents[2] / "reports" / "forward_forecast.md"
FORECAST_YEARS = [2025, 2026]


def get_best_methods():
    return pd.read_sql(
        "SELECT company_id, metric, method FROM backtest_summary WHERE is_best_method = TRUE",
        ENGINE
    )


def main():
    best = get_best_methods()
    if best.empty:
        print("No backtest_summary rows found -- run backtest.py first.")
        return

    companies = pd.read_sql("SELECT company_id, ticker FROM companies", ENGINE)
    rows = []
    for _, b in best.iterrows():
        table, column = METRICS[b.metric]
        series = get_series(b.company_id, table, column)
        if series.empty:
            continue
        method_fn = METHODS[b.method]
        preds = method_fn(series.fiscal_year.tolist(), series.value.tolist(), FORECAST_YEARS)
        for fy, pred in preds.items():
            if pred is None:
                continue
            rows.append(dict(
                company_id=b.company_id, metric=b.metric, method=b.method,
                train_cutoff_year=int(series.fiscal_year.max()), forecast_year=fy,
                predicted_value=pred, actual_value=None, abs_pct_error=None,
            ))

    df = pd.DataFrame(rows)
    if df.empty:
        print("No forecasts generated.")
        return

    # append (not truncate) -- these are distinct forward forecasts, not backtest rows
    with ENGINE.connect() as conn:
        conn.execute(text(
            "DELETE FROM forecast_results WHERE actual_value IS NULL AND forecast_year IN :years"
        ), {"years": tuple(FORECAST_YEARS)})
        conn.commit()
    df.to_sql("forecast_results", ENGINE, if_exists="append", index=False)

    merged = df.merge(companies, on="company_id")
    lines = ["# FROS Forward Forecast (2025-2026)",
             "\nEach company/metric uses whichever method had the lowest backtest MAPE. "
             "These are genuine unknowns as of this build -- actual_value will be NULL "
             "until real 2025/2026 filings are ingested.\n"]
    for ticker, g in merged.groupby("ticker"):
        lines.append(f"## {ticker}")
        lines.append("| Metric | Method (best per backtest) | 2025 | 2026 |")
        lines.append("|---|---|---|---|")
        for metric, gm in g.groupby("metric"):
            gm = gm.sort_values("forecast_year")
            vals = {r.forecast_year: r.predicted_value for _, r in gm.iterrows()}
            method = gm.method.iloc[0]
            v25 = f"{vals.get(2025):,.2f}" if 2025 in vals else "-"
            v26 = f"{vals.get(2026):,.2f}" if 2026 in vals else "-"
            lines.append(f"| {metric} | {method} | {v25} | {v26} |")
        lines.append("")

    REPORT_PATH.parent.mkdir(exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines))
    print(f"Wrote {len(df)} forward forecasts. Report: {REPORT_PATH}")


if __name__ == "__main__":
    main()
