"""
Backtesting Engine

The core idea (this was the strongest part of the redesign proposal):
don't just forecast into the unknown future and call it done. Instead,
pretend you're standing at an earlier cutoff year, forecast forward
using only data available up to that point, and compare against the
actual values we already have on record for those "future" years.
Since we know the actual outcome, the forecast error is measurable,
not just plausible-looking.

Example: train on 2020-2022 only, forecast 2023 and 2024, then compare
those forecasts to the real 2023/2024 values already in the database.
This is standard walk-forward backtesting, just applied to annual
financial statement data instead of daily price data.

Usage:
    python3 backtest.py                  # backtests every company+metric
    python3 backtest.py --ticker AAPL    # one company
"""
import argparse
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text

sys.path.insert(0, str(Path(__file__).resolve().parent))
from forecast_methods import METHODS

import os
DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/fros"
)  # localhost default preserves local-dev behavior; docker-compose overrides
   # this to point at the "db" service instead, since containers can't reach
   # each other via localhost -- each has its own network namespace.
ENGINE = create_engine(DATABASE_URL)
REPORT_PATH = Path(__file__).resolve().parents[2] / "reports" / "forecast_backtest_report.md"

METRICS = {
    "revenue": ("income_statement", "revenue"),
    "net_income": ("income_statement", "net_income"),
    "eps_diluted": ("income_statement", "eps_diluted"),
    "free_cash_flow": ("cash_flow_statement", "free_cash_flow"),
}


def get_series(company_id, table, column):
    # table/column are f-string-interpolated because SQL parameter binding
    # can't parameterize identifiers (table/column names) -- only values.
    # This is safe here specifically because table/column only ever come
    # from the hardcoded METRICS dict above, never from external input.
    # company_id, which CAN originate from user input (--ticker), is
    # properly bound as a parameter instead of interpolated.
    query = text(
        f"SELECT fiscal_year, {column} AS value FROM {table} "
        f"WHERE company_id = :company_id AND {column} IS NOT NULL "
        f"ORDER BY fiscal_year"
    )
    df = pd.read_sql(query, ENGINE, params={"company_id": company_id})
    return df


def walk_forward_backtest(company_id, metric, table, column, min_train_years=3, horizon=1):
    """
    For every possible cutoff year (leaving at least min_train_years to
    train on and at least `horizon` years afterward to test against),
    forecast forward and record predicted vs actual.
    """
    series = get_series(company_id, table, column)
    if len(series) < min_train_years + horizon:
        return []  # not enough history to backtest at all

    years_all = series.fiscal_year.tolist()
    values_all = series.value.tolist()
    results = []

    for cutoff_idx in range(min_train_years - 1, len(years_all) - horizon):
        cutoff_year = years_all[cutoff_idx]
        train_years = years_all[:cutoff_idx + 1]
        train_values = values_all[:cutoff_idx + 1]
        test_years = years_all[cutoff_idx + 1: cutoff_idx + 1 + horizon]
        test_actuals = values_all[cutoff_idx + 1: cutoff_idx + 1 + horizon]

        for method_name, method_fn in METHODS.items():
            preds = method_fn(train_years, train_values, test_years)
            for fy, actual in zip(test_years, test_actuals):
                pred = preds.get(fy)
                if pred is None or actual is None:
                    continue
                abs_pct_err = abs(pred - actual) / abs(actual) if actual else None
                results.append(dict(
                    company_id=company_id, metric=metric, method=method_name,
                    train_cutoff_year=cutoff_year, forecast_year=fy,
                    predicted_value=pred, actual_value=actual, abs_pct_error=abs_pct_err,
                ))
    return results


def summarize(results_df):
    """MAE / RMSE / MAPE per company+metric+method, and flags the best method."""
    summaries = []
    for (cid, metric, method), g in results_df.groupby(["company_id", "metric", "method"]):
        errors = g.predicted_value - g.actual_value
        mae = errors.abs().mean()
        rmse = np.sqrt((errors ** 2).mean())
        mape = g.abs_pct_error.mean() * 100
        summaries.append(dict(company_id=cid, metric=metric, method=method,
                               n_forecasts=len(g), mae=mae, rmse=rmse, mape=mape))
    summary_df = pd.DataFrame(summaries)
    if summary_df.empty:
        return summary_df
    summary_df["is_best_method"] = False
    for (cid, metric), g in summary_df.groupby(["company_id", "metric"]):
        best_idx = g.mape.idxmin()
        summary_df.loc[best_idx, "is_best_method"] = True
    return summary_df


def write_to_db(results_df, summary_df):
    with ENGINE.connect() as conn:
        conn.execute(text("TRUNCATE TABLE forecast_results, backtest_summary RESTART IDENTITY"))
        conn.commit()
    if not results_df.empty:
        results_df.to_sql("forecast_results", ENGINE, if_exists="append", index=False)
    if not summary_df.empty:
        summary_df.to_sql("backtest_summary", ENGINE, if_exists="append", index=False)


def write_report(summary_df, companies):
    lines = ["# FROS Forecast Backtest Report",
             "\nWalk-forward backtest: for each possible cutoff year, models train on "
             "years up to the cutoff only, forecast 1 year ahead, and are scored against "
             "the actual value already on record for that year.\n"]

    merged = summary_df.merge(companies[["company_id", "ticker"]], on="company_id")
    for ticker, g in merged.groupby("ticker"):
        lines.append(f"## {ticker}")
        lines.append("| Metric | Method | N | MAE | RMSE | MAPE | Best |")
        lines.append("|---|---|---|---|---|---|---|")
        for _, r in g.sort_values(["metric", "mape"]).iterrows():
            best_mark = "⭐" if r.is_best_method else ""
            lines.append(f"| {r.metric} | {r.method} | {r.n_forecasts} | "
                          f"{r.mae:,.2f} | {r.rmse:,.2f} | {r.mape:.2f}% | {best_mark} |")
        lines.append("")

    overall_mape = merged[merged.is_best_method].mape.mean() if not merged.empty else None
    lines.append("## Overall")
    lines.append(f"**Mean MAPE across best method per company/metric: "
                  f"{overall_mape:.2f}%**" if overall_mape is not None else "No results.")

    REPORT_PATH.parent.mkdir(exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ticker", default=None)
    args = parser.parse_args()

    if args.ticker:
        companies = pd.read_sql(
            text("SELECT company_id, ticker FROM companies WHERE ticker = :ticker"),
            ENGINE, params={"ticker": args.ticker},
        )
    else:
        companies = pd.read_sql("SELECT company_id, ticker FROM companies", ENGINE)

    all_results = []
    for _, comp in companies.iterrows():
        for metric, (table, column) in METRICS.items():
            all_results += walk_forward_backtest(comp.company_id, metric, table, column)

    results_df = pd.DataFrame(all_results)
    if results_df.empty:
        print("No backtest results -- not enough historical data.")
        return

    summary_df = summarize(results_df)
    write_to_db(results_df, summary_df)
    write_report(summary_df, companies)

    print(summary_df.sort_values(["company_id", "metric", "mape"]).to_string(index=False))
    print(f"\nReport written to {REPORT_PATH}")


if __name__ == "__main__":
    main()
