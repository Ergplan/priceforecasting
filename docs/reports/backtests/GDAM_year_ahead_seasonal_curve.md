# Backtest: seasonal_curve, GDAM, year_ahead

Run `9cb5f74bbe9c`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 2,312,640 block forecasts, of which 1,903,008 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 1,903,008 | 1,508 | 1,527 | 0.987 | 2,167 | 0.311 | 754 | 0.732 | 356,563 | 0.531 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 396,460 | 1,931 | 1,971 | 0.980 | 2,427 | 0.280 | 965 | 0.794 | 162,089 | 0.745 |
| morning | 237,876 | 1,655 | 1,658 | 0.998 | 2,315 | 0.322 | 828 | 0.721 | 34,598 | 0.324 |
| night | 634,336 | 1,840 | 1,823 | 1.009 | 2,614 | 0.306 | 920 | 0.698 | 156,169 | 0.366 |
| solar | 634,336 | 857 | 905 | 0.947 | 1,248 | 0.331 | 429 | 0.730 | 3,707 | 0.056 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,920 | 1,252 | 1,466 | 0.854 | 1,755 | 0.262 | 626 | 0.800 | 33,560 | 0.762 |
| 1 | 182,592 | 1,408 | 1,501 | 0.938 | 1,986 | 0.291 | 704 | 0.777 | 34,206 | 0.673 |
| 2 | 176,928 | 1,489 | 1,536 | 0.969 | 2,110 | 0.305 | 744 | 0.739 | 32,762 | 0.633 |
| 3 | 171,264 | 1,555 | 1,572 | 0.989 | 2,191 | 0.320 | 777 | 0.734 | 31,267 | 0.537 |
| 4 | 165,600 | 1,583 | 1,589 | 0.996 | 2,227 | 0.328 | 792 | 0.713 | 30,033 | 0.488 |
| 5 | 160,032 | 1,586 | 1,570 | 1.010 | 2,246 | 0.329 | 793 | 0.724 | 28,761 | 0.466 |
| 6 | 154,272 | 1,552 | 1,523 | 1.019 | 2,229 | 0.321 | 776 | 0.735 | 28,153 | 0.472 |
| 7 | 148,704 | 1,516 | 1,483 | 1.022 | 2,229 | 0.312 | 758 | 0.749 | 27,277 | 0.481 |
| 8 | 142,944 | 1,485 | 1,464 | 1.014 | 2,197 | 0.304 | 742 | 0.722 | 26,855 | 0.493 |
| 9 | 137,376 | 1,510 | 1,514 | 0.998 | 2,231 | 0.307 | 755 | 0.723 | 26,908 | 0.439 |
| 10 | 131,232 | 1,584 | 1,549 | 1.023 | 2,302 | 0.324 | 792 | 0.679 | 26,306 | 0.418 |
| 11 | 125,664 | 1,631 | 1,569 | 1.039 | 2,357 | 0.335 | 816 | 0.650 | 25,418 | 0.409 |
| 12 | 24,480 | 1,719 | 1,522 | 1.130 | 2,417 | 0.356 | 860 | 0.684 | 5,057 | 0.464 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 66 | 696 | 0.143 | 926 | 0.138 |
| 1 | 64 | 889 | 0.178 | 1,011 | 0.181 |
| 2 | 58 | 1,067 | 0.215 | 1,076 | 0.191 |
| 3 | 56 | 1,120 | 0.225 | 1,123 | 0.186 |
| 4 | 56 | 1,163 | 0.232 | 1,147 | 0.182 |
| 5 | 54 | 1,137 | 0.225 | 1,114 | 0.186 |
| 6 | 52 | 1,088 | 0.212 | 1,059 | 0.184 |
| 7 | 50 | 1,005 | 0.191 | 994 | 0.182 |
| 8 | 48 | 974 | 0.185 | 1,034 | 0.180 |
| 9 | 46 | 1,012 | 0.192 | 1,098 | 0.180 |
| 10 | 44 | 1,106 | 0.209 | 1,133 | 0.184 |
| 11 | 21 | 1,140 | 0.212 | 1,184 | 0.189 |
