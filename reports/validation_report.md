# FROS Data Validation Report

Generated: 2026-07-31T09:46:06
Scope: 16 companies (full warehouse)

**Result: 13/14 checks passed, 1 failed**

## Integrity
| Check | Status | Details |
|---|---|---|
| No duplicate tickers | ✅ PASS | - |
| No missing values -- income_statement | ❌ FAIL | 2 nulls in income_statement.net_income |
| No missing values -- balance_sheet | ✅ PASS | - |
| No duplicate keys -- income_statement | ✅ PASS | - |
| No duplicate keys -- balance_sheet | ✅ PASS | - |
| Foreign key integrity | ✅ PASS | - |
| No duplicate (company, date) in stock_prices | ✅ PASS | - |

## Accounting
| Check | Status | Details |
|---|---|---|
| Assets = Liabilities + Equity | ✅ PASS | - |
| Gross Profit <= Revenue | ✅ PASS | - |
| Net Income <= Revenue | ✅ PASS | - |

## Plausibility
| Check | Status | Details |
|---|---|---|
| Stock prices > 0 | ✅ PASS | - |
| High >= Open,Close,Low and Low <= Open,Close | ✅ PASS | - |
| Revenue growth within ±200% | ✅ PASS | - |
| Ratios within plausible bounds | ✅ PASS | - |
