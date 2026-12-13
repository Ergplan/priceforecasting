# Backtest: ridge_long, GDAM, month_ahead

Run `90492815b52b`. Issues 2024-06-16 to 2026-12-01 (60 issues, 66 refits). 172,800 block forecasts, of which 170,784 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 4 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 170,784 | 1,412 | 1,480 | 0.954 | 1,997 | 0.300 | 706 | 0.852 | 31,140 | 0.820 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 35,580 | 1,657 | 1,848 | 0.897 | 2,168 | 0.245 | 828 | 0.877 | 14,389 | 0.927 |
| morning | 21,348 | 1,472 | 1,635 | 0.900 | 2,046 | 0.284 | 736 | 0.859 | 2,955 | 0.801 |
| night | 56,928 | 1,675 | 1,729 | 0.969 | 2,310 | 0.282 | 838 | 0.822 | 13,488 | 0.723 |
| solar | 56,928 | 975 | 945 | 1.032 | 1,455 | 0.359 | 487 | 0.863 | 308 | 0.263 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 165,216 | 1,405 | 1,479 | 0.950 | 1,985 | 0.298 | 703 | 0.852 | 30,133 | 0.823 |
| 1 | 5,568 | 1,625 | 1,535 | 1.059 | 2,315 | 0.352 | 813 | 0.851 | 1,007 | 0.751 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 29 | 833 | 0.171 | 958 | 0.123 |
