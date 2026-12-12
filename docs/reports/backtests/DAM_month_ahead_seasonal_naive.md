# Backtest: seasonal_naive, DAM, month_ahead

Run `12e15a1cb5d6`. Issues 2024-01-01 to 2026-12-01 (71 issues, 71 refits). 204,480 block forecasts, of which 202,272 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 202,272 | 1,480 | 1,480 | 1.000 | 2,177 | 0.327 | 740 | 0.787 | 36,529 | 0.602 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 42,140 | 1,961 | 1,961 | 1.000 | 2,491 | 0.306 | 981 | 0.781 | 16,483 | 0.761 |
| morning | 25,284 | 1,623 | 1,623 | 1.000 | 2,401 | 0.333 | 812 | 0.787 | 3,951 | 0.375 |
| night | 67,424 | 1,701 | 1,701 | 1.000 | 2,511 | 0.311 | 850 | 0.785 | 14,830 | 0.500 |
| solar | 67,424 | 906 | 906 | 1.000 | 1,367 | 0.353 | 453 | 0.794 | 1,265 | 0.448 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 195,648 | 1,477 | 1,477 | 1.000 | 2,173 | 0.325 | 739 | 0.788 | 35,416 | 0.603 |
| 1 | 6,624 | 1,569 | 1,569 | 1.000 | 2,277 | 0.364 | 784 | 0.782 | 1,113 | 0.566 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 35 | 922 | 0.193 | 922 | 0.152 |
