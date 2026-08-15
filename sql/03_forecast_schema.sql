-- ============================================================
-- Forecast Engine schema: stores every forecast made, and the
-- backtest error metrics used to pick the best method per metric.
-- ============================================================

CREATE TABLE IF NOT EXISTS forecast_results (
    forecast_id        SERIAL PRIMARY KEY,
    company_id           INTEGER NOT NULL REFERENCES companies(company_id) ON DELETE CASCADE,
    metric                 VARCHAR(30) NOT NULL,      -- 'revenue', 'net_income', 'eps_diluted', 'free_cash_flow'
    method                    VARCHAR(30) NOT NULL,   -- 'linear_trend', 'moving_average', 'exp_smoothing'
    train_cutoff_year           INTEGER NOT NULL,     -- last year of data the model was allowed to see
    forecast_year                  INTEGER NOT NULL,  -- year being predicted
    predicted_value                   NUMERIC(24,4),
    actual_value                         NUMERIC(24,4),   -- NULL if truly unknown (real future); filled once known
    abs_pct_error                           NUMERIC(10,4), -- NULL until actual_value is known
    created_at                                 TIMESTAMP DEFAULT NOW(),
    UNIQUE(company_id, metric, method, train_cutoff_year, forecast_year)
);

CREATE TABLE IF NOT EXISTS backtest_summary (
    summary_id       SERIAL PRIMARY KEY,
    company_id         INTEGER NOT NULL REFERENCES companies(company_id) ON DELETE CASCADE,
    metric                VARCHAR(30) NOT NULL,
    method                   VARCHAR(30) NOT NULL,
    n_forecasts                 INTEGER NOT NULL,
    mae                            NUMERIC(24,4),   -- Mean Absolute Error, in metric's native units
    rmse                              NUMERIC(24,4), -- Root Mean Squared Error, same units
    mape                                 NUMERIC(10,4),  -- Mean Absolute Percentage Error
    is_best_method                          BOOLEAN DEFAULT FALSE,  -- lowest MAPE for this company+metric
    created_at                                 TIMESTAMP DEFAULT NOW(),
    UNIQUE(company_id, metric, method)
);

CREATE INDEX IF NOT EXISTS idx_forecast_company_metric ON forecast_results(company_id, metric);
CREATE INDEX IF NOT EXISTS idx_backtest_company_metric ON backtest_summary(company_id, metric);
