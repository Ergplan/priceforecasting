# Backtest: seasonal_naive, GDAM, year_ahead

Run `14c4acd469e1`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 2,312,640 block forecasts, of which 1,903,008 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 1,903,008 | 1,527 | 1,527 | 1.000 | 2,234 | 0.313 | 764 | 0.743 | 356,563 | 0.441 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 396,460 | 1,971 | 1,971 | 1.000 | 2,459 | 0.288 | 985 | 0.734 | 162,089 | 0.650 |
| morning | 237,876 | 1,658 | 1,658 | 1.000 | 2,394 | 0.320 | 829 | 0.765 | 34,598 | 0.266 |
| night | 634,336 | 1,823 | 1,823 | 1.000 | 2,666 | 0.304 | 912 | 0.737 | 156,169 | 0.273 |
| solar | 634,336 | 905 | 905 | 1.000 | 1,389 | 0.336 | 453 | 0.746 | 3,707 | 0.039 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,920 | 1,466 | 1,466 | 1.000 | 2,099 | 0.298 | 733 | 0.802 | 33,560 | 0.600 |
| 1 | 182,592 | 1,501 | 1,501 | 1.000 | 2,159 | 0.305 | 750 | 0.788 | 34,206 | 0.569 |
| 2 | 176,928 | 1,536 | 1,536 | 1.000 | 2,205 | 0.313 | 768 | 0.771 | 32,762 | 0.530 |
| 3 | 171,264 | 1,572 | 1,572 | 1.000 | 2,241 | 0.323 | 786 | 0.772 | 31,267 | 0.507 |
| 4 | 165,600 | 1,589 | 1,589 | 1.000 | 2,264 | 0.327 | 795 | 0.771 | 30,033 | 0.470 |
| 5 | 160,032 | 1,570 | 1,570 | 1.000 | 2,261 | 0.324 | 785 | 0.768 | 28,761 | 0.430 |
| 6 | 154,272 | 1,523 | 1,523 | 1.000 | 2,233 | 0.314 | 762 | 0.752 | 28,153 | 0.410 |
| 7 | 148,704 | 1,483 | 1,483 | 1.000 | 2,220 | 0.306 | 741 | 0.733 | 27,277 | 0.372 |
| 8 | 142,944 | 1,464 | 1,464 | 1.000 | 2,210 | 0.301 | 732 | 0.709 | 26,855 | 0.345 |
| 9 | 137,376 | 1,514 | 1,514 | 1.000 | 2,282 | 0.310 | 757 | 0.682 | 26,908 | 0.322 |
| 10 | 131,232 | 1,549 | 1,549 | 1.000 | 2,334 | 0.318 | 774 | 0.663 | 26,306 | 0.311 |
| 11 | 125,664 | 1,569 | 1,569 | 1.000 | 2,355 | 0.324 | 785 | 0.647 | 25,418 | 0.316 |
| 12 | 24,480 | 1,522 | 1,522 | 1.000 | 2,258 | 0.318 | 761 | 0.687 | 5,057 | 0.415 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 66 | 926 | 0.180 | 926 | 0.159 |
| 1 | 64 | 1,011 | 0.196 | 1,011 | 0.180 |
| 2 | 58 | 1,076 | 0.210 | 1,076 | 0.181 |
| 3 | 56 | 1,123 | 0.219 | 1,123 | 0.178 |
| 4 | 56 | 1,147 | 0.224 | 1,147 | 0.177 |
| 5 | 54 | 1,114 | 0.215 | 1,114 | 0.180 |
| 6 | 52 | 1,059 | 0.202 | 1,059 | 0.177 |
| 7 | 50 | 994 | 0.186 | 994 | 0.174 |
| 8 | 48 | 1,034 | 0.192 | 1,034 | 0.169 |
| 9 | 46 | 1,098 | 0.203 | 1,098 | 0.170 |
| 10 | 44 | 1,133 | 0.209 | 1,133 | 0.171 |
| 11 | 21 | 1,184 | 0.218 | 1,184 | 0.168 |
