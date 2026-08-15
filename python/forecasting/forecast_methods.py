"""
Forecast Methods

With only 4-5 annual observations per company (the reality of yearly
financial statement data -- this isn't a high-frequency series problem),
ARIMA/Prophet/XGBoost are overkill and prone to overfitting on 5 data
points. Three classical, appropriately-simple methods instead:

  1. linear_trend      -- OLS regression of value on year, extrapolated.
                           Good when growth is roughly steady.
  2. moving_average     -- naive average of the last N years. Good
                           baseline; assumes no trend.
  3. exp_smoothing      -- Holt's linear trend method (double exponential
                           smoothing). Weights recent years more heavily
                           than a flat moving average.

All three are tried; backtest.py picks whichever has the lowest MAPE
per company+metric, rather than assuming one method is always best.
"""
import numpy as np
from statsmodels.tsa.holtwinters import Holt


def linear_trend_forecast(years, values, forecast_years):
    years = np.array(years, dtype=float)
    values = np.array(values, dtype=float)
    if len(years) < 2:
        return {fy: None for fy in forecast_years}
    coeffs = np.polyfit(years, values, deg=1)
    slope, intercept = coeffs
    return {fy: float(slope * fy + intercept) for fy in forecast_years}


def moving_average_forecast(years, values, forecast_years, window=3):
    values = np.array(values, dtype=float)
    if len(values) == 0:
        return {fy: None for fy in forecast_years}
    avg = values[-window:].mean()
    # naive MA has no trend -- same flat prediction for every future year
    return {fy: float(avg) for fy in forecast_years}


def exp_smoothing_forecast(years, values, forecast_years):
    values = np.array(values, dtype=float)
    if len(values) < 3:
        # Holt's method needs at least a few points to fit trend + level;
        # fall back to linear trend for very short series
        return linear_trend_forecast(years, values, forecast_years)
    try:
        model = Holt(values, initialization_method="estimated").fit(optimized=True)
        n_ahead = max(forecast_years) - max(years)
        preds = model.forecast(int(n_ahead))
        # preds is indexed 1..n_ahead relative to last training year
        result = {}
        for fy in forecast_years:
            idx = fy - max(years) - 1
            if 0 <= idx < len(preds):
                result[fy] = float(preds[idx])
            else:
                result[fy] = None
        return result
    except Exception:
        return linear_trend_forecast(years, values, forecast_years)


METHODS = {
    "linear_trend": linear_trend_forecast,
    "moving_average": moving_average_forecast,
    "exp_smoothing": exp_smoothing_forecast,
}
