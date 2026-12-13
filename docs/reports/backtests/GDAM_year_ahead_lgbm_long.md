# Backtest: lgbm_long, GDAM, year_ahead

Run `5ac60706461c`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 2,312,640 block forecasts, of which 1,903,008 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 1,903,008 | 1,492 | 1,527 | 0.977 | 2,251 | 0.307 | 746 | 0.771 | 356,563 | 0.597 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 396,460 | 1,844 | 1,971 | 0.936 | 2,414 | 0.272 | 922 | 0.829 | 162,089 | 0.834 |
| morning | 237,876 | 1,671 | 1,658 | 1.008 | 2,456 | 0.325 | 835 | 0.771 | 34,598 | 0.413 |
| night | 634,336 | 1,885 | 1,823 | 1.034 | 2,774 | 0.314 | 943 | 0.700 | 156,169 | 0.404 |
| solar | 634,336 | 811 | 905 | 0.896 | 1,267 | 0.316 | 406 | 0.805 | 3,707 | 0.054 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,920 | 1,246 | 1,466 | 0.850 | 1,908 | 0.255 | 623 | 0.848 | 33,560 | 0.723 |
| 1 | 182,592 | 1,435 | 1,501 | 0.956 | 2,180 | 0.292 | 717 | 0.828 | 34,206 | 0.701 |
| 2 | 176,928 | 1,517 | 1,536 | 0.988 | 2,274 | 0.309 | 758 | 0.807 | 32,762 | 0.679 |
| 3 | 171,264 | 1,562 | 1,572 | 0.994 | 2,321 | 0.319 | 781 | 0.782 | 31,267 | 0.622 |
| 4 | 165,600 | 1,575 | 1,589 | 0.991 | 2,327 | 0.323 | 787 | 0.750 | 30,033 | 0.586 |
| 5 | 160,032 | 1,560 | 1,570 | 0.993 | 2,300 | 0.321 | 780 | 0.732 | 28,761 | 0.563 |
| 6 | 154,272 | 1,513 | 1,523 | 0.993 | 2,274 | 0.313 | 756 | 0.724 | 28,153 | 0.544 |
| 7 | 148,704 | 1,461 | 1,483 | 0.986 | 2,239 | 0.304 | 731 | 0.728 | 27,277 | 0.524 |
| 8 | 142,944 | 1,451 | 1,464 | 0.991 | 2,233 | 0.301 | 725 | 0.735 | 26,855 | 0.526 |
| 9 | 137,376 | 1,493 | 1,514 | 0.987 | 2,286 | 0.306 | 747 | 0.732 | 26,908 | 0.538 |
| 10 | 131,232 | 1,538 | 1,549 | 0.993 | 2,333 | 0.318 | 769 | 0.773 | 26,306 | 0.544 |
| 11 | 125,664 | 1,584 | 1,569 | 1.010 | 2,368 | 0.331 | 792 | 0.773 | 25,418 | 0.558 |
| 12 | 24,480 | 1,634 | 1,522 | 1.074 | 2,390 | 0.338 | 817 | 0.788 | 5,057 | 0.463 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 66 | 823 | 0.161 | 926 | 0.146 |
| 1 | 64 | 1,033 | 0.198 | 1,011 | 0.175 |
| 2 | 58 | 1,121 | 0.218 | 1,076 | 0.184 |
| 3 | 56 | 1,166 | 0.228 | 1,123 | 0.183 |
| 4 | 56 | 1,122 | 0.220 | 1,147 | 0.182 |
| 5 | 54 | 1,075 | 0.209 | 1,114 | 0.181 |
| 6 | 52 | 1,009 | 0.192 | 1,059 | 0.181 |
| 7 | 50 | 948 | 0.178 | 994 | 0.176 |
| 8 | 48 | 948 | 0.178 | 1,034 | 0.178 |
| 9 | 46 | 978 | 0.183 | 1,098 | 0.183 |
| 10 | 44 | 1,082 | 0.205 | 1,133 | 0.187 |
| 11 | 21 | 1,178 | 0.227 | 1,184 | 0.187 |
