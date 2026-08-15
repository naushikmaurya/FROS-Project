-- ============================================================
-- Migration: source tracking, so every number is traceable back
-- to "real SEC filing" vs "synthetic" -- addresses the auditability
-- gap in the original design.
-- ============================================================

ALTER TABLE income_statement ADD COLUMN IF NOT EXISTS data_source VARCHAR(20) DEFAULT 'synthetic';
ALTER TABLE balance_sheet ADD COLUMN IF NOT EXISTS data_source VARCHAR(20) DEFAULT 'synthetic';
ALTER TABLE cash_flow_statement ADD COLUMN IF NOT EXISTS data_source VARCHAR(20) DEFAULT 'synthetic';

CREATE TABLE IF NOT EXISTS filings (
    filing_id       SERIAL PRIMARY KEY,
    company_id        INTEGER NOT NULL REFERENCES companies(company_id) ON DELETE CASCADE,
    fiscal_year         INTEGER NOT NULL,
    form_type              VARCHAR(10) NOT NULL,   -- '10-K', '10-Q'
    accession_number         VARCHAR(30) NOT NULL,
    filed_date                  DATE,
    source_url                     TEXT,
    UNIQUE(company_id, fiscal_year, form_type)
);

CREATE TABLE IF NOT EXISTS etl_runs (
    run_id          SERIAL PRIMARY KEY,
    run_type          VARCHAR(20) NOT NULL,   -- 'synthetic_full', 'sec_real_upsert'
    started_at           TIMESTAMP DEFAULT NOW(),
    completed_at            TIMESTAMP,
    rows_loaded                 INTEGER,
    status                          VARCHAR(20),
    notes                              TEXT
);
