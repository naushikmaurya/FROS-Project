# FROS Forward Forecast (2025-2026)

Each company/metric uses whichever method had the lowest backtest MAPE. These are genuine unknowns as of this build -- actual_value will be NULL until real 2025/2026 filings are ingested.

## AAPL
| Metric | Method (best per backtest) | 2025 | 2026 |
|---|---|---|---|
| eps_diluted | exp_smoothing | 4.92 | 5.26 |
| free_cash_flow | linear_trend | 113,013,629,928.83 | 123,859,922,635.67 |
| net_income | exp_smoothing | 98,685,570,157.74 | 104,412,352,824.17 |
| revenue | linear_trend | 428,100,400,373.60 | 448,065,367,188.29 |

## AMZN
| Metric | Method (best per backtest) | 2025 | 2026 |
|---|---|---|---|
| eps_diluted | exp_smoothing | 13.41 | 15.51 |
| free_cash_flow | exp_smoothing | 261,679,456,120.86 | 307,338,920,866.51 |
| net_income | linear_trend | 214,368,695,101.98 | 232,285,929,817.89 |
| revenue | linear_trend | 1,050,999,522,479.88 | 1,150,576,804,733.09 |

## COST
| Metric | Method (best per backtest) | 2025 | 2026 |
|---|---|---|---|
| eps_diluted | moving_average | 0.87 | 0.87 |
| free_cash_flow | moving_average | 16,313,237,241.04 | 16,313,237,241.04 |
| net_income | moving_average | 7,911,993,730.66 | 7,911,993,730.66 |
| revenue | exp_smoothing | 406,945,928,070.81 | 424,203,458,564.17 |

## CVX
| Metric | Method (best per backtest) | 2025 | 2026 |
|---|---|---|---|
| eps_diluted | moving_average | 4.30 | 4.30 |
| free_cash_flow | moving_average | 22,199,155,704.31 | 22,199,155,704.31 |
| net_income | moving_average | 27,412,784,234.12 | 27,412,784,234.12 |
| revenue | linear_trend | 297,527,472,937.22 | 314,215,352,557.82 |

## GS
| Metric | Method (best per backtest) | 2025 | 2026 |
|---|---|---|---|
| eps_diluted | exp_smoothing | 8.83 | 9.26 |
| free_cash_flow | linear_trend | 19,081,245,231.12 | 20,047,751,194.49 |
| net_income | linear_trend | 16,451,609,680.72 | 17,258,732,570.92 |
| revenue | exp_smoothing | 62,646,897,540.37 | 65,548,767,941.07 |

## JNJ
| Metric | Method (best per backtest) | 2025 | 2026 |
|---|---|---|---|
| eps_diluted | exp_smoothing | 6.63 | 7.04 |
| free_cash_flow | linear_trend | 26,477,088,924.98 | 27,814,531,045.62 |
| net_income | linear_trend | 23,787,199,155.47 | 25,247,548,953.89 |
| revenue | exp_smoothing | 125,600,579,538.68 | 131,284,775,665.68 |

## JPM
| Metric | Method (best per backtest) | 2025 | 2026 |
|---|---|---|---|
| eps_diluted | linear_trend | 9.54 | 10.15 |
| free_cash_flow | linear_trend | 54,145,572,985.83 | 57,515,541,854.21 |
| net_income | linear_trend | 47,860,366,678.73 | 50,929,290,160.75 |
| revenue | linear_trend | 171,203,508,923.52 | 180,451,506,144.78 |

## KO
| Metric | Method (best per backtest) | 2025 | 2026 |
|---|---|---|---|
| eps_diluted | exp_smoothing | 6.37 | 6.82 |
| free_cash_flow | linear_trend | 11,168,463,246.77 | 11,659,023,117.12 |
| net_income | exp_smoothing | 9,744,177,440.96 | 10,425,584,396.98 |
| revenue | linear_trend | 45,314,418,533.13 | 46,526,999,595.43 |

## MA
| Metric | Method (best per backtest) | 2025 | 2026 |
|---|---|---|---|
| eps_diluted | exp_smoothing | 11.93 | 12.57 |
| free_cash_flow | exp_smoothing | 10,205,091,627.07 | 10,652,570,684.57 |
| net_income | exp_smoothing | 8,996,624,691.90 | 9,370,490,210.90 |
| revenue | linear_trend | 33,227,965,700.01 | 34,841,781,736.64 |

## META
| Metric | Method (best per backtest) | 2025 | 2026 |
|---|---|---|---|
| eps_diluted | linear_trend | 9.61 | 10.27 |
| free_cash_flow | exp_smoothing | 39,121,419,821.85 | 41,930,791,836.54 |
| net_income | exp_smoothing | 38,871,277,768.85 | 41,393,703,448.04 |
| revenue | exp_smoothing | 198,749,609,064.13 | 217,393,696,007.49 |

## MSFT
| Metric | Method (best per backtest) | 2025 | 2026 |
|---|---|---|---|
| eps_diluted | linear_trend | 9.30 | 9.74 |
| free_cash_flow | exp_smoothing | 73,837,445,012.24 | 77,977,374,747.66 |
| net_income | exp_smoothing | 66,714,310,590.06 | 69,721,287,007.08 |
| revenue | moving_average | 270,889,477,006.57 | 270,889,477,006.57 |

## NVDA
| Metric | Method (best per backtest) | 2025 | 2026 |
|---|---|---|---|
| eps_diluted | moving_average | 5.86 | 5.86 |
| free_cash_flow | moving_average | 28,518,959,271.97 | 28,518,959,271.97 |
| net_income | exp_smoothing | 33,251,420,188.17 | 35,666,050,945.16 |
| revenue | linear_trend | 146,757,609,437.82 | 156,294,224,981.97 |

## PFE
| Metric | Method (best per backtest) | 2025 | 2026 |
|---|---|---|---|
| eps_diluted | exp_smoothing | 7.97 | 8.42 |
| free_cash_flow | linear_trend | 14,151,630,856.55 | 14,824,653,464.36 |
| net_income | exp_smoothing | 13,243,041,915.23 | 13,918,653,001.06 |
| revenue | linear_trend | 67,453,355,388.02 | 70,333,806,372.61 |

## V
| Metric | Method (best per backtest) | 2025 | 2026 |
|---|---|---|---|
| eps_diluted | moving_average | 7.36 | 7.36 |
| free_cash_flow | moving_average | 9,705,904,077.00 | 9,705,904,077.00 |
| net_income | exp_smoothing | 9,061,973,700.12 | 9,408,609,343.01 |
| revenue | linear_trend | 35,031,316,944.62 | 36,918,337,904.58 |

## WMT
| Metric | Method (best per backtest) | 2025 | 2026 |
|---|---|---|---|
| eps_diluted | exp_smoothing | 0.20 | 0.00 |
| free_cash_flow | moving_average | 31,024,952,983.48 | 31,024,952,983.48 |
| net_income | linear_trend | 3,396,104,673.46 | 72,411,533.03 |
| revenue | exp_smoothing | 698,824,300,388.61 | 706,981,706,271.09 |

## XOM
| Metric | Method (best per backtest) | 2025 | 2026 |
|---|---|---|---|
| eps_diluted | moving_average | 2.34 | 2.34 |
| free_cash_flow | linear_trend | 37,422,159,663.07 | 40,229,866,256.68 |
| net_income | moving_average | 36,409,476,960.52 | 36,409,476,960.52 |
| revenue | moving_average | 370,567,194,583.72 | 370,567,194,583.72 |
