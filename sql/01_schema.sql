-- ============================================================
-- Financial Research Operating System (FROS) — Database Schema
-- ============================================================

DROP TABLE IF EXISTS financial_health_score CASCADE;
DROP TABLE IF EXISTS financial_ratios CASCADE;
DROP TABLE IF EXISTS stock_prices CASCADE;
DROP TABLE IF EXISTS cash_flow_statement CASCADE;
DROP TABLE IF EXISTS balance_sheet CASCADE;
DROP TABLE IF EXISTS income_statement CASCADE;
DROP TABLE IF EXISTS macro_indicators CASCADE;
DROP TABLE IF EXISTS companies CASCADE;

-- ----------------------------------------------------------
-- Parent table: every other table references company_id
-- ----------------------------------------------------------
CREATE TABLE companies (
    company_id      SERIAL PRIMARY KEY,
    ticker          VARCHAR(10) UNIQUE NOT NULL,
    company_name    VARCHAR(150) NOT NULL,
    sector          VARCHAR(80) NOT NULL,
    industry        VARCHAR(100) NOT NULL,
    exchange        VARCHAR(20) NOT NULL,
    country         VARCHAR(60) NOT NULL DEFAULT 'USA',
    created_at      TIMESTAMP DEFAULT NOW()
);

-- ----------------------------------------------------------
-- Income Statement (annual, per company per fiscal year)
-- ----------------------------------------------------------
CREATE TABLE income_statement (
    income_id           SERIAL PRIMARY KEY,
    company_id           INTEGER NOT NULL REFERENCES companies(company_id) ON DELETE CASCADE,
    fiscal_year          INTEGER NOT NULL,
    revenue               NUMERIC(20,2),
    cost_of_revenue       NUMERIC(20,2),
    gross_profit          NUMERIC(20,2),
    operating_expenses    NUMERIC(20,2),
    operating_income      NUMERIC(20,2),
    interest_expense      NUMERIC(20,2),
    pretax_income         NUMERIC(20,2),
    tax_expense            NUMERIC(20,2),
    net_income             NUMERIC(20,2),
    eps_diluted            NUMERIC(10,4),
    shares_diluted          NUMERIC(20,2),
    UNIQUE(company_id, fiscal_year)
);

-- ----------------------------------------------------------
-- Balance Sheet (annual, point-in-time at fiscal year end)
-- ----------------------------------------------------------
CREATE TABLE balance_sheet (
    balance_id            SERIAL PRIMARY KEY,
    company_id             INTEGER NOT NULL REFERENCES companies(company_id) ON DELETE CASCADE,
    fiscal_year             INTEGER NOT NULL,
    cash_and_equivalents     NUMERIC(20,2),
    short_term_investments   NUMERIC(20,2),
    accounts_receivable       NUMERIC(20,2),
    inventory                  NUMERIC(20,2),
    total_current_assets        NUMERIC(20,2),
    ppe_net                       NUMERIC(20,2),
    goodwill_intangibles           NUMERIC(20,2),
    total_assets                    NUMERIC(20,2),
    accounts_payable                 NUMERIC(20,2),
    short_term_debt                   NUMERIC(20,2),
    total_current_liabilities          NUMERIC(20,2),
    long_term_debt                       NUMERIC(20,2),
    total_liabilities                     NUMERIC(20,2),
    total_equity                           NUMERIC(20,2),
    UNIQUE(company_id, fiscal_year)
);

-- ----------------------------------------------------------
-- Cash Flow Statement (annual)
-- ----------------------------------------------------------
CREATE TABLE cash_flow_statement (
    cashflow_id          SERIAL PRIMARY KEY,
    company_id             INTEGER NOT NULL REFERENCES companies(company_id) ON DELETE CASCADE,
    fiscal_year              INTEGER NOT NULL,
    operating_cash_flow        NUMERIC(20,2),
    capital_expenditure         NUMERIC(20,2),
    free_cash_flow                NUMERIC(20,2),
    investing_cash_flow            NUMERIC(20,2),
    financing_cash_flow             NUMERIC(20,2),
    dividends_paid                    NUMERIC(20,2),
    net_change_in_cash                 NUMERIC(20,2),
    UNIQUE(company_id, fiscal_year)
);

-- ----------------------------------------------------------
-- Daily stock prices
-- ----------------------------------------------------------
CREATE TABLE stock_prices (
    price_id       BIGSERIAL PRIMARY KEY,
    company_id      INTEGER NOT NULL REFERENCES companies(company_id) ON DELETE CASCADE,
    price_date        DATE NOT NULL,
    open_price          NUMERIC(12,4),
    high_price            NUMERIC(12,4),
    low_price               NUMERIC(12,4),
    close_price               NUMERIC(12,4),
    adj_close_price             NUMERIC(12,4),
    volume                        BIGINT,
    UNIQUE(company_id, price_date)
);

-- ----------------------------------------------------------
-- Macroeconomic indicators (not tied to a single company)
-- ----------------------------------------------------------
CREATE TABLE macro_indicators (
    macro_id       SERIAL PRIMARY KEY,
    indicator_code  VARCHAR(30) NOT NULL,   -- e.g. 'FEDFUNDS', 'CPIAUCSL', 'GDP', 'UNRATE', 'DGS10'
    indicator_name   VARCHAR(120) NOT NULL,
    obs_date            DATE NOT NULL,
    value                  NUMERIC(14,4),
    UNIQUE(indicator_code, obs_date)
);

-- ----------------------------------------------------------
-- Computed financial ratios (output of the analytics engine)
-- ----------------------------------------------------------
CREATE TABLE financial_ratios (
    ratio_id        SERIAL PRIMARY KEY,
    company_id        INTEGER NOT NULL REFERENCES companies(company_id) ON DELETE CASCADE,
    fiscal_year          INTEGER NOT NULL,
    gross_margin           NUMERIC(10,4),
    operating_margin         NUMERIC(10,4),
    net_margin                 NUMERIC(10,4),
    roe                          NUMERIC(10,4),
    roa                            NUMERIC(10,4),
    current_ratio                    NUMERIC(10,4),
    quick_ratio                        NUMERIC(10,4),
    debt_to_equity                       NUMERIC(10,4),
    interest_coverage                      NUMERIC(10,4),
    asset_turnover                           NUMERIC(10,4),
    inventory_turnover                         NUMERIC(10,4),
    revenue_growth_yoy                           NUMERIC(10,4),
    eps_growth_yoy                                 NUMERIC(10,4),
    fcf_margin                                       NUMERIC(10,4),
    pe_ratio                                           NUMERIC(10,4),
    ps_ratio                                             NUMERIC(10,4),
    UNIQUE(company_id, fiscal_year)
);

-- ----------------------------------------------------------
-- Composite financial health score
-- ----------------------------------------------------------
CREATE TABLE financial_health_score (
    score_id       SERIAL PRIMARY KEY,
    company_id       INTEGER NOT NULL REFERENCES companies(company_id) ON DELETE CASCADE,
    fiscal_year         INTEGER NOT NULL,
    profitability_score    NUMERIC(6,2),
    liquidity_score           NUMERIC(6,2),
    leverage_score              NUMERIC(6,2),
    growth_score                   NUMERIC(6,2),
    overall_score                    NUMERIC(6,2),
    rating                              VARCHAR(20),
    UNIQUE(company_id, fiscal_year)
);

-- ----------------------------------------------------------
-- Indexes for query performance
-- ----------------------------------------------------------
CREATE INDEX idx_income_company_year ON income_statement(company_id, fiscal_year);
CREATE INDEX idx_balance_company_year ON balance_sheet(company_id, fiscal_year);
CREATE INDEX idx_cashflow_company_year ON cash_flow_statement(company_id, fiscal_year);
CREATE INDEX idx_prices_company_date ON stock_prices(company_id, price_date);
CREATE INDEX idx_macro_code_date ON macro_indicators(indicator_code, obs_date);
CREATE INDEX idx_ratios_company_year ON financial_ratios(company_id, fiscal_year);
CREATE INDEX idx_companies_sector ON companies(sector);
