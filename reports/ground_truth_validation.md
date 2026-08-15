# FROS Ground-Truth Validation Report

Generated: 2026-07-31T09:52:23

## AAPL FY2024

| Metric | SEC Value | FROS Value | Difference | Status |
|---|---|---|---|---|
| revenue | 391,035,000,000 | 391,035,000,000 | 0.00% | ✅ PASS |
| net_income | 93,736,000,000 | nan | nan | ⚪ N/A (not computed) |
| total_assets | 364,980,000,000 | 464,854,072,463 | 27.36% | ❌ FAIL |
| total_liabilities | 308,030,000,000 | -162,295,531,316 | 152.69% | ❌ FAIL |
| total_equity | 56,950,000,000 | 627,149,603,780 | 1001.23% | ❌ FAIL |
| net_margin | 0.2397 | 0.2013 | 3.84pp | ❌ FAIL |
| roe | 1.6459 | 0.1512 | 149.47pp | ❌ FAIL |
| roa | 0.2568 | 0.2040 | 5.28pp | ❌ FAIL |
| debt_to_equity | 5.4088 | 0.2133 | 5.20 | ❌ FAIL |

**MAPE (dollar metrics): 295.32%**
**RMSE (dollar metrics, $): 372,930,463,997**
**Accuracy (within tolerance): 12.5%**

**Trend validation:** ❌ FAIL
  - AAPL 2022->2023: SEC direction down, FROS direction up
  - AAPL 2023->2024: SEC direction up, FROS direction down

## AAPL FY2023

| Metric | SEC Value | FROS Value | Difference | Status |
|---|---|---|---|---|
| revenue | 383,285,000,000 | 409,236,721,462 | 6.77% | ❌ FAIL |

**MAPE (dollar metrics): 6.77%**
**RMSE (dollar metrics, $): 25,951,721,462**
**Accuracy (within tolerance): 0.0%**

**Trend validation:** ❌ FAIL
  - AAPL 2022->2023: SEC direction down, FROS direction up
  - AAPL 2023->2024: SEC direction up, FROS direction down

## AAPL FY2022

| Metric | SEC Value | FROS Value | Difference | Status |
|---|---|---|---|---|
| revenue | 394,328,000,000 | 374,149,073,206 | 5.12% | ❌ FAIL |

**MAPE (dollar metrics): 5.12%**
**RMSE (dollar metrics, $): 20,178,926,794**
**Accuracy (within tolerance): 0.0%**

**Trend validation:** ❌ FAIL
  - AAPL 2022->2023: SEC direction down, FROS direction up
  - AAPL 2023->2024: SEC direction up, FROS direction down

## AAPL FY2021

| Metric | SEC Value | FROS Value | Difference | Status |
|---|---|---|---|---|
| revenue | 365,817,000,000 | 341,556,356,644 | 6.63% | ❌ FAIL |

**MAPE (dollar metrics): 6.63%**
**RMSE (dollar metrics, $): 24,260,643,356**
**Accuracy (within tolerance): 0.0%**

**Trend validation:** ❌ FAIL
  - AAPL 2022->2023: SEC direction down, FROS direction up
  - AAPL 2023->2024: SEC direction up, FROS direction down

## AAPL FY2020

| Metric | SEC Value | FROS Value | Difference | Status |
|---|---|---|---|---|
| revenue | 274,515,000,000 | 325,050,348,336 | 18.41% | ❌ FAIL |

**MAPE (dollar metrics): 18.41%**
**RMSE (dollar metrics, $): 50,535,348,336**
**Accuracy (within tolerance): 0.0%**

**Trend validation:** ❌ FAIL
  - AAPL 2022->2023: SEC direction down, FROS direction up
  - AAPL 2023->2024: SEC direction up, FROS direction down

## Overall Summary
| Category | Result |
|---|---|
| SEC Comparison Accuracy | 2.5% |