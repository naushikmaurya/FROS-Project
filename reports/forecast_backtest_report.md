# FROS Forecast Backtest Report

Walk-forward backtest: for each possible cutoff year, models train on years up to the cutoff only, forecast 1 year ahead, and are scored against the actual value already on record for that year.

## AAPL
| Metric | Method | N | MAE | RMSE | MAPE | Best |
|---|---|---|---|---|---|---|
| eps_diluted | exp_smoothing | 1 | 0.29 | 0.29 | 7.10% | ⭐ |
| eps_diluted | linear_trend | 1 | 0.29 | 0.29 | 7.10% |  |
| eps_diluted | moving_average | 1 | 0.57 | 0.57 | 13.71% |  |
| free_cash_flow | linear_trend | 2 | 3,576,784,842.18 | 3,749,262,239.34 | 3.62% | ⭐ |
| free_cash_flow | exp_smoothing | 2 | 4,329,397,257.80 | 4,332,017,431.08 | 4.49% |  |
| free_cash_flow | moving_average | 2 | 22,650,495,465.93 | 22,726,505,868.15 | 23.31% |  |
| net_income | exp_smoothing | 2 | 2,974,309,714.85 | 3,012,316,435.10 | 3.33% | ⭐ |
| net_income | linear_trend | 2 | 3,789,392,942.98 | 4,450,883,689.45 | 4.33% |  |
| net_income | moving_average | 2 | 12,234,995,307.11 | 12,241,963,477.36 | 13.60% |  |
| revenue | linear_trend | 2 | 27,985,243,880.60 | 31,641,806,308.33 | 7.08% | ⭐ |
| revenue | moving_average | 2 | 39,186,205,814.94 | 45,504,335,882.40 | 9.67% |  |
| revenue | exp_smoothing | 2 | 40,269,200,506.96 | 42,321,783,033.31 | 10.14% |  |

## AMZN
| Metric | Method | N | MAE | RMSE | MAPE | Best |
|---|---|---|---|---|---|---|
| eps_diluted | exp_smoothing | 2 | 0.85 | 1.07 | 7.76% | ⭐ |
| eps_diluted | linear_trend | 2 | 0.85 | 1.07 | 7.76% |  |
| eps_diluted | moving_average | 2 | 2.16 | 2.27 | 20.55% |  |
| free_cash_flow | exp_smoothing | 2 | 26,093,832,062.08 | 26,264,931,057.44 | 13.88% | ⭐ |
| free_cash_flow | linear_trend | 2 | 33,023,046,994.26 | 34,360,402,061.40 | 16.74% |  |
| free_cash_flow | moving_average | 2 | 48,475,389,228.73 | 51,696,853,686.29 | 24.32% |  |
| net_income | linear_trend | 2 | 15,645,836,236.25 | 19,537,593,315.18 | 7.76% | ⭐ |
| net_income | exp_smoothing | 2 | 15,793,020,666.63 | 17,827,755,690.86 | 8.03% |  |
| net_income | moving_average | 2 | 39,599,712,425.25 | 41,718,592,522.35 | 20.55% |  |
| revenue | linear_trend | 2 | 10,717,101,730.86 | 12,997,713,790.76 | 1.14% | ⭐ |
| revenue | exp_smoothing | 2 | 45,766,704,416.66 | 45,935,965,380.54 | 5.07% |  |
| revenue | moving_average | 2 | 200,804,888,564.88 | 201,064,998,343.45 | 22.30% |  |

## COST
| Metric | Method | N | MAE | RMSE | MAPE | Best |
|---|---|---|---|---|---|---|
| eps_diluted | moving_average | 2 | 0.12 | 0.13 | 13.93% | ⭐ |
| eps_diluted | linear_trend | 2 | 0.18 | 0.22 | 17.63% |  |
| eps_diluted | exp_smoothing | 2 | 0.18 | 0.22 | 17.63% |  |
| free_cash_flow | moving_average | 2 | 6,573,169,873.71 | 8,286,031,319.12 | 60.02% | ⭐ |
| free_cash_flow | linear_trend | 2 | 9,897,424,985.86 | 10,527,832,511.92 | 82.50% |  |
| free_cash_flow | exp_smoothing | 2 | 16,132,814,468.08 | 16,145,994,727.02 | 121.71% |  |
| net_income | moving_average | 2 | 1,123,399,899.48 | 1,174,217,967.95 | 13.93% | ⭐ |
| net_income | linear_trend | 2 | 1,597,636,687.70 | 1,985,835,394.96 | 17.63% |  |
| net_income | exp_smoothing | 2 | 2,023,740,180.21 | 2,106,870,902.96 | 23.52% |  |
| revenue | exp_smoothing | 2 | 15,557,704,142.58 | 16,970,672,521.70 | 4.18% | ⭐ |
| revenue | linear_trend | 2 | 16,028,022,503.49 | 18,400,032,537.80 | 4.33% |  |
| revenue | moving_average | 2 | 33,541,476,304.87 | 34,382,781,230.68 | 8.77% |  |

## CVX
| Metric | Method | N | MAE | RMSE | MAPE | Best |
|---|---|---|---|---|---|---|
| eps_diluted | moving_average | 2 | 0.31 | 0.42 | 6.75% | ⭐ |
| eps_diluted | exp_smoothing | 2 | 0.79 | 0.99 | 20.34% |  |
| eps_diluted | linear_trend | 2 | 0.79 | 0.99 | 20.34% |  |
| free_cash_flow | moving_average | 2 | 3,432,227,260.50 | 4,250,304,660.03 | 13.91% | ⭐ |
| free_cash_flow | linear_trend | 2 | 6,613,591,835.19 | 7,099,236,467.28 | 33.21% |  |
| free_cash_flow | exp_smoothing | 2 | 7,529,344,360.79 | 7,583,281,093.63 | 36.04% |  |
| net_income | moving_average | 2 | 1,991,822,087.49 | 2,671,287,580.29 | 6.75% | ⭐ |
| net_income | exp_smoothing | 2 | 4,204,130,780.57 | 5,412,412,661.27 | 17.01% |  |
| net_income | linear_trend | 2 | 5,058,935,697.32 | 6,316,110,186.15 | 20.34% |  |
| revenue | linear_trend | 2 | 11,605,104,087.90 | 15,239,716,587.27 | 4.26% | ⭐ |
| revenue | exp_smoothing | 2 | 13,911,514,538.98 | 15,452,870,350.51 | 5.10% |  |
| revenue | moving_average | 2 | 31,718,664,129.07 | 33,552,690,481.24 | 11.62% |  |

## GS
| Metric | Method | N | MAE | RMSE | MAPE | Best |
|---|---|---|---|---|---|---|
| eps_diluted | exp_smoothing | 2 | 0.73 | 0.74 | 8.74% | ⭐ |
| eps_diluted | linear_trend | 2 | 0.73 | 0.74 | 8.74% |  |
| eps_diluted | moving_average | 2 | 1.08 | 1.12 | 12.92% |  |
| free_cash_flow | linear_trend | 2 | 1,814,613,684.28 | 2,068,969,290.98 | 10.18% | ⭐ |
| free_cash_flow | exp_smoothing | 2 | 2,347,318,930.42 | 2,395,815,986.87 | 13.07% |  |
| free_cash_flow | moving_average | 2 | 2,653,440,883.98 | 2,654,491,609.95 | 14.71% |  |
| net_income | linear_trend | 2 | 1,354,763,972.81 | 1,370,461,843.67 | 8.74% | ⭐ |
| net_income | exp_smoothing | 2 | 1,378,899,060.96 | 1,411,093,334.12 | 8.87% |  |
| net_income | moving_average | 2 | 2,017,240,155.66 | 2,095,806,831.47 | 12.92% |  |
| revenue | exp_smoothing | 2 | 1,441,777,847.72 | 1,796,172,745.35 | 2.47% | ⭐ |
| revenue | linear_trend | 2 | 1,718,245,500.96 | 1,847,373,207.95 | 2.94% |  |
| revenue | moving_average | 2 | 6,729,754,922.65 | 6,808,171,477.92 | 11.46% |  |

## JNJ
| Metric | Method | N | MAE | RMSE | MAPE | Best |
|---|---|---|---|---|---|---|
| eps_diluted | exp_smoothing | 2 | 0.11 | 0.11 | 1.87% | ⭐ |
| eps_diluted | linear_trend | 2 | 0.11 | 0.11 | 1.87% |  |
| eps_diluted | moving_average | 2 | 0.74 | 0.74 | 12.30% |  |
| free_cash_flow | linear_trend | 2 | 895,800,953.48 | 1,161,612,485.49 | 3.67% | ⭐ |
| free_cash_flow | exp_smoothing | 2 | 996,147,938.77 | 998,657,805.46 | 4.04% |  |
| free_cash_flow | moving_average | 2 | 2,916,213,681.99 | 2,954,695,092.89 | 11.83% |  |
| net_income | linear_trend | 2 | 400,897,461.41 | 405,780,309.49 | 1.87% | ⭐ |
| net_income | exp_smoothing | 2 | 885,675,977.10 | 885,677,909.28 | 4.12% |  |
| net_income | moving_average | 2 | 2,638,398,634.93 | 2,648,587,227.25 | 12.30% |  |
| revenue | exp_smoothing | 2 | 920,637,306.22 | 1,029,658,906.47 | 0.77% | ⭐ |
| revenue | linear_trend | 2 | 2,418,315,034.81 | 2,553,806,645.94 | 2.08% |  |
| revenue | moving_average | 2 | 13,408,855,535.67 | 13,409,300,423.05 | 11.43% |  |

## JPM
| Metric | Method | N | MAE | RMSE | MAPE | Best |
|---|---|---|---|---|---|---|
| eps_diluted | linear_trend | 2 | 1.14 | 1.35 | 13.05% | ⭐ |
| eps_diluted | exp_smoothing | 2 | 1.14 | 1.35 | 13.05% |  |
| eps_diluted | moving_average | 2 | 1.70 | 1.70 | 19.10% |  |
| free_cash_flow | linear_trend | 2 | 6,102,770,553.80 | 7,793,398,229.41 | 11.94% | ⭐ |
| free_cash_flow | exp_smoothing | 2 | 6,695,502,989.52 | 7,849,527,477.55 | 13.13% |  |
| free_cash_flow | moving_average | 2 | 9,150,265,674.28 | 9,478,269,604.40 | 17.99% |  |
| net_income | linear_trend | 2 | 5,742,017,266.19 | 6,758,643,132.50 | 13.05% | ⭐ |
| net_income | moving_average | 2 | 8,515,008,214.64 | 8,528,233,048.06 | 19.10% |  |
| net_income | exp_smoothing | 2 | 8,959,301,663.92 | 8,966,111,499.04 | 20.09% |  |
| revenue | linear_trend | 2 | 11,930,667,998.40 | 12,067,672,860.14 | 7.55% | ⭐ |
| revenue | exp_smoothing | 2 | 14,640,110,990.64 | 14,642,485,353.81 | 9.19% |  |
| revenue | moving_average | 2 | 22,621,723,926.65 | 22,779,347,990.50 | 14.15% |  |

## KO
| Metric | Method | N | MAE | RMSE | MAPE | Best |
|---|---|---|---|---|---|---|
| eps_diluted | exp_smoothing | 2 | 0.34 | 0.48 | 6.21% | ⭐ |
| eps_diluted | moving_average | 2 | 0.53 | 0.57 | 9.17% |  |
| eps_diluted | linear_trend | 2 | 0.65 | 0.65 | 11.37% |  |
| free_cash_flow | linear_trend | 2 | 973,673,091.25 | 1,124,035,157.21 | 9.22% | ⭐ |
| free_cash_flow | exp_smoothing | 2 | 1,294,416,119.94 | 1,338,460,656.08 | 12.20% |  |
| free_cash_flow | moving_average | 2 | 1,408,785,988.31 | 1,408,952,010.42 | 13.22% |  |
| net_income | exp_smoothing | 2 | 526,271,863.72 | 734,207,664.95 | 6.27% | ⭐ |
| net_income | moving_average | 2 | 810,689,693.65 | 871,120,363.11 | 9.17% |  |
| net_income | linear_trend | 2 | 988,397,586.70 | 989,172,959.68 | 11.37% |  |
| revenue | linear_trend | 2 | 710,490,384.26 | 780,650,869.85 | 1.63% | ⭐ |
| revenue | exp_smoothing | 2 | 1,062,264,866.86 | 1,080,606,486.09 | 2.44% |  |
| revenue | moving_average | 2 | 2,702,218,423.49 | 2,717,878,046.95 | 6.20% |  |

## MA
| Metric | Method | N | MAE | RMSE | MAPE | Best |
|---|---|---|---|---|---|---|
| eps_diluted | exp_smoothing | 2 | 0.45 | 0.47 | 4.19% | ⭐ |
| eps_diluted | linear_trend | 2 | 0.45 | 0.47 | 4.19% |  |
| eps_diluted | moving_average | 2 | 1.19 | 1.22 | 10.85% |  |
| free_cash_flow | exp_smoothing | 2 | 175,150,320.09 | 176,266,224.07 | 1.84% | ⭐ |
| free_cash_flow | linear_trend | 2 | 227,708,900.88 | 227,830,498.65 | 2.40% |  |
| free_cash_flow | moving_average | 2 | 759,610,797.44 | 765,414,847.79 | 8.03% |  |
| net_income | exp_smoothing | 2 | 326,356,053.64 | 455,776,474.25 | 3.64% | ⭐ |
| net_income | linear_trend | 2 | 353,354,769.68 | 367,253,440.22 | 4.19% |  |
| net_income | moving_average | 2 | 938,026,467.23 | 963,577,434.04 | 10.85% |  |
| revenue | linear_trend | 2 | 1,388,435,545.00 | 1,642,934,371.30 | 4.37% | ⭐ |
| revenue | exp_smoothing | 2 | 1,618,002,243.98 | 2,018,501,633.45 | 5.05% |  |
| revenue | moving_average | 2 | 3,355,151,836.62 | 3,576,360,158.08 | 10.72% |  |

## META
| Metric | Method | N | MAE | RMSE | MAPE | Best |
|---|---|---|---|---|---|---|
| eps_diluted | linear_trend | 2 | 0.45 | 0.47 | 5.27% | ⭐ |
| eps_diluted | exp_smoothing | 2 | 0.45 | 0.47 | 5.27% |  |
| eps_diluted | moving_average | 2 | 1.43 | 1.43 | 16.49% |  |
| free_cash_flow | exp_smoothing | 2 | 759,276,848.81 | 797,452,374.56 | 2.09% | ⭐ |
| free_cash_flow | linear_trend | 2 | 1,542,656,678.82 | 1,552,701,543.00 | 4.30% |  |
| free_cash_flow | moving_average | 2 | 5,699,736,471.82 | 5,708,225,483.44 | 15.95% |  |
| net_income | exp_smoothing | 2 | 1,838,088,810.13 | 1,887,995,683.39 | 5.23% | ⭐ |
| net_income | linear_trend | 2 | 1,849,007,530.34 | 1,927,668,345.77 | 5.27% |  |
| net_income | moving_average | 2 | 5,859,307,622.35 | 5,859,571,350.95 | 16.49% |  |
| revenue | exp_smoothing | 2 | 8,730,662,574.41 | 10,666,461,402.92 | 5.32% | ⭐ |
| revenue | linear_trend | 2 | 11,140,509,937.38 | 11,258,915,287.00 | 6.59% |  |
| revenue | moving_average | 2 | 33,770,172,694.07 | 33,880,891,033.04 | 19.75% |  |

## MSFT
| Metric | Method | N | MAE | RMSE | MAPE | Best |
|---|---|---|---|---|---|---|
| eps_diluted | linear_trend | 1 | 0.29 | 0.29 | 3.40% | ⭐ |
| eps_diluted | exp_smoothing | 1 | 0.29 | 0.29 | 3.40% |  |
| eps_diluted | moving_average | 1 | 1.01 | 1.01 | 11.96% |  |
| free_cash_flow | exp_smoothing | 2 | 9,066,652,934.87 | 12,388,246,249.26 | 11.84% | ⭐ |
| free_cash_flow | linear_trend | 2 | 9,233,289,713.91 | 12,623,791,444.46 | 12.06% |  |
| free_cash_flow | moving_average | 2 | 12,621,404,838.41 | 15,445,371,630.73 | 17.12% |  |
| net_income | exp_smoothing | 1 | 1,889,046,511.91 | 1,889,046,511.91 | 3.07% | ⭐ |
| net_income | linear_trend | 1 | 2,094,243,695.54 | 2,094,243,695.54 | 3.40% |  |
| net_income | moving_average | 1 | 7,359,281,553.10 | 7,359,281,553.10 | 11.96% |  |
| revenue | moving_average | 2 | 45,153,038,947.89 | 49,056,086,618.65 | 15.87% | ⭐ |
| revenue | linear_trend | 2 | 48,562,821,614.15 | 60,975,080,385.97 | 19.35% |  |
| revenue | exp_smoothing | 2 | 50,798,820,526.07 | 61,226,523,106.59 | 20.07% |  |

## NVDA
| Metric | Method | N | MAE | RMSE | MAPE | Best |
|---|---|---|---|---|---|---|
| eps_diluted | moving_average | 2 | 0.70 | 0.75 | 11.43% | ⭐ |
| eps_diluted | exp_smoothing | 2 | 0.68 | 0.83 | 12.22% |  |
| eps_diluted | linear_trend | 2 | 0.68 | 0.83 | 12.22% |  |
| free_cash_flow | moving_average | 2 | 1,928,395,627.06 | 1,980,621,115.29 | 6.89% | ⭐ |
| free_cash_flow | exp_smoothing | 2 | 2,282,549,406.50 | 2,284,977,984.12 | 8.13% |  |
| free_cash_flow | linear_trend | 2 | 3,785,987,046.17 | 3,945,468,285.78 | 13.54% |  |
| net_income | exp_smoothing | 2 | 2,660,433,728.20 | 3,542,354,705.74 | 10.02% | ⭐ |
| net_income | moving_average | 2 | 3,371,685,505.30 | 3,640,953,248.45 | 11.43% |  |
| net_income | linear_trend | 2 | 3,290,851,312.32 | 3,996,551,942.64 | 12.22% |  |
| revenue | linear_trend | 2 | 3,926,584,611.27 | 4,055,894,028.61 | 2.94% | ⭐ |
| revenue | exp_smoothing | 2 | 4,219,686,076.98 | 4,763,336,557.98 | 3.11% |  |
| revenue | moving_average | 2 | 18,850,811,328.78 | 19,075,449,168.74 | 14.20% |  |

## PFE
| Metric | Method | N | MAE | RMSE | MAPE | Best |
|---|---|---|---|---|---|---|
| eps_diluted | exp_smoothing | 2 | 0.66 | 0.69 | 8.93% | ⭐ |
| eps_diluted | linear_trend | 2 | 0.66 | 0.69 | 8.93% |  |
| eps_diluted | moving_average | 2 | 0.85 | 0.98 | 11.29% |  |
| free_cash_flow | linear_trend | 2 | 1,211,783,569.39 | 1,481,213,820.06 | 8.73% | ⭐ |
| free_cash_flow | moving_average | 2 | 1,528,447,323.65 | 1,913,860,282.89 | 10.96% |  |
| free_cash_flow | exp_smoothing | 2 | 1,579,953,291.04 | 2,032,248,060.54 | 11.26% |  |
| net_income | exp_smoothing | 2 | 1,026,157,687.63 | 1,066,000,674.84 | 8.28% | ⭐ |
| net_income | linear_trend | 2 | 1,109,072,058.42 | 1,157,374,180.40 | 8.93% |  |
| net_income | moving_average | 2 | 1,436,661,820.59 | 1,652,830,479.14 | 11.29% |  |
| revenue | linear_trend | 2 | 2,891,893,394.32 | 3,369,876,750.76 | 4.46% | ⭐ |
| revenue | exp_smoothing | 2 | 3,040,009,589.69 | 3,711,242,663.76 | 4.66% |  |
| revenue | moving_average | 2 | 6,035,061,649.13 | 6,566,431,899.10 | 9.39% |  |

## V
| Metric | Method | N | MAE | RMSE | MAPE | Best |
|---|---|---|---|---|---|---|
| eps_diluted | moving_average | 2 | 0.62 | 0.75 | 7.99% | ⭐ |
| eps_diluted | linear_trend | 2 | 0.61 | 0.61 | 8.12% |  |
| eps_diluted | exp_smoothing | 2 | 0.61 | 0.61 | 8.12% |  |
| free_cash_flow | moving_average | 2 | 715,186,684.45 | 993,773,586.36 | 6.77% | ⭐ |
| free_cash_flow | exp_smoothing | 2 | 919,375,320.01 | 941,206,274.39 | 9.27% |  |
| free_cash_flow | linear_trend | 2 | 1,029,605,246.02 | 1,032,922,729.16 | 10.50% |  |
| net_income | exp_smoothing | 2 | 606,571,270.94 | 609,769,879.38 | 7.16% | ⭐ |
| net_income | moving_average | 2 | 704,397,469.16 | 843,110,196.21 | 7.99% |  |
| net_income | linear_trend | 2 | 685,659,693.38 | 686,721,658.97 | 8.12% |  |
| revenue | linear_trend | 2 | 1,209,871,466.73 | 1,243,740,800.96 | 3.84% | ⭐ |
| revenue | exp_smoothing | 2 | 1,366,079,438.43 | 1,569,030,310.62 | 4.17% |  |
| revenue | moving_average | 2 | 3,558,334,792.84 | 3,636,968,017.96 | 11.04% |  |

## WMT
| Metric | Method | N | MAE | RMSE | MAPE | Best |
|---|---|---|---|---|---|---|
| eps_diluted | exp_smoothing | 2 | 0.15 | 0.21 | 29.63% | ⭐ |
| eps_diluted | linear_trend | 2 | 0.15 | 0.21 | 29.63% |  |
| eps_diluted | moving_average | 2 | 0.41 | 0.42 | 83.94% |  |
| free_cash_flow | moving_average | 2 | 8,238,988,203.32 | 9,806,919,681.90 | 20.90% | ⭐ |
| free_cash_flow | linear_trend | 2 | 12,610,928,069.79 | 16,896,698,356.05 | 31.26% |  |
| free_cash_flow | exp_smoothing | 2 | 13,841,949,556.11 | 16,572,382,694.02 | 35.07% |  |
| net_income | linear_trend | 2 | 2,585,418,231.94 | 3,577,602,678.99 | 29.63% | ⭐ |
| net_income | exp_smoothing | 2 | 4,547,769,567.01 | 6,268,992,477.45 | 56.35% |  |
| net_income | moving_average | 2 | 6,970,792,291.56 | 7,164,529,401.98 | 83.95% |  |
| revenue | exp_smoothing | 2 | 2,660,132,527.29 | 2,930,202,762.53 | 0.39% | ⭐ |
| revenue | linear_trend | 2 | 4,092,563,117.05 | 4,447,594,430.05 | 0.59% |  |
| revenue | moving_average | 2 | 19,008,506,118.91 | 19,161,107,290.09 | 2.76% |  |

## XOM
| Metric | Method | N | MAE | RMSE | MAPE | Best |
|---|---|---|---|---|---|---|
| eps_diluted | moving_average | 2 | 0.28 | 0.34 | 10.74% | ⭐ |
| eps_diluted | linear_trend | 2 | 0.37 | 0.39 | 14.66% |  |
| eps_diluted | exp_smoothing | 2 | 0.37 | 0.39 | 14.66% |  |
| free_cash_flow | linear_trend | 2 | 7,864,910,265.08 | 7,906,685,936.99 | 23.15% | ⭐ |
| free_cash_flow | moving_average | 2 | 8,257,103,033.51 | 8,494,062,919.91 | 23.61% |  |
| free_cash_flow | exp_smoothing | 2 | 8,518,646,354.73 | 8,518,788,381.82 | 24.85% |  |
| net_income | moving_average | 2 | 4,352,427,472.78 | 5,258,543,698.86 | 10.75% | ⭐ |
| net_income | exp_smoothing | 2 | 5,475,919,360.48 | 5,776,863,923.09 | 13.91% |  |
| net_income | linear_trend | 2 | 5,755,203,775.79 | 6,004,487,452.25 | 14.66% |  |
| revenue | moving_average | 2 | 14,798,600,404.25 | 18,229,005,982.61 | 3.85% | ⭐ |
| revenue | exp_smoothing | 2 | 17,738,550,118.40 | 19,682,042,957.02 | 4.65% |  |
| revenue | linear_trend | 2 | 17,969,103,717.00 | 19,290,199,926.39 | 4.72% |  |

## Overall
**Mean MAPE across best method per company/metric: 8.83%**