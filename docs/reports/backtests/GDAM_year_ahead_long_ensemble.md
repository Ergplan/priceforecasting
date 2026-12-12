# Backtest: long_ensemble, GDAM, year_ahead

Run `9cf3cb9f5b59`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 2,312,640 block forecasts, of which 1,903,008 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 1,903,008 | 1,463 | 1,527 | 0.958 | 2,150 | 0.299 | 732 | 0.560 | 356,563 | 0.314 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 396,460 | 1,848 | 1,971 | 0.938 | 2,326 | 0.268 | 924 | 0.538 | 162,089 | 0.509 |
| morning | 237,876 | 1,615 | 1,658 | 0.974 | 2,329 | 0.312 | 808 | 0.578 | 34,598 | 0.181 |
| night | 634,336 | 1,822 | 1,823 | 0.999 | 2,637 | 0.300 | 911 | 0.548 | 156,169 | 0.147 |
| solar | 634,336 | 808 | 905 | 0.892 | 1,222 | 0.314 | 404 | 0.579 | 3,707 | 0.023 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,920 | 1,198 | 1,466 | 0.817 | 1,754 | 0.246 | 599 | 0.661 | 33,560 | 0.495 |
| 1 | 182,592 | 1,373 | 1,501 | 0.915 | 2,018 | 0.280 | 686 | 0.623 | 34,206 | 0.397 |
| 2 | 176,928 | 1,462 | 1,536 | 0.952 | 2,132 | 0.296 | 731 | 0.593 | 32,762 | 0.357 |
| 3 | 171,264 | 1,527 | 1,572 | 0.971 | 2,203 | 0.311 | 764 | 0.570 | 31,267 | 0.347 |
| 4 | 165,600 | 1,551 | 1,589 | 0.976 | 2,223 | 0.318 | 776 | 0.551 | 30,033 | 0.334 |
| 5 | 160,032 | 1,547 | 1,570 | 0.985 | 2,220 | 0.318 | 773 | 0.526 | 28,761 | 0.301 |
| 6 | 154,272 | 1,502 | 1,523 | 0.986 | 2,196 | 0.309 | 751 | 0.535 | 28,153 | 0.277 |
| 7 | 148,704 | 1,456 | 1,483 | 0.982 | 2,177 | 0.300 | 728 | 0.539 | 27,277 | 0.254 |
| 8 | 142,944 | 1,429 | 1,464 | 0.976 | 2,151 | 0.292 | 714 | 0.530 | 26,855 | 0.244 |
| 9 | 137,376 | 1,464 | 1,514 | 0.967 | 2,196 | 0.297 | 732 | 0.518 | 26,908 | 0.224 |
| 10 | 131,232 | 1,522 | 1,549 | 0.983 | 2,258 | 0.311 | 761 | 0.507 | 26,306 | 0.224 |
| 11 | 125,664 | 1,573 | 1,569 | 1.002 | 2,310 | 0.324 | 786 | 0.517 | 25,418 | 0.259 |
| 12 | 24,480 | 1,648 | 1,522 | 1.083 | 2,361 | 0.340 | 824 | 0.519 | 5,057 | 0.123 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 66 | 702 | 0.139 | 926 | 0.129 |
| 1 | 64 | 918 | 0.178 | 1,011 | 0.169 |
| 2 | 58 | 1,065 | 0.210 | 1,076 | 0.179 |
| 3 | 56 | 1,117 | 0.221 | 1,123 | 0.177 |
| 4 | 56 | 1,122 | 0.222 | 1,147 | 0.175 |
| 5 | 54 | 1,087 | 0.212 | 1,114 | 0.177 |
| 6 | 52 | 1,022 | 0.196 | 1,059 | 0.176 |
| 7 | 50 | 933 | 0.175 | 994 | 0.172 |
| 8 | 48 | 906 | 0.169 | 1,034 | 0.172 |
| 9 | 46 | 926 | 0.172 | 1,098 | 0.175 |
| 10 | 44 | 1,037 | 0.195 | 1,133 | 0.178 |
| 11 | 21 | 1,135 | 0.214 | 1,184 | 0.179 |
