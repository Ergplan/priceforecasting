# Backtest: seasonal_curve, DAM, month_ahead

Run `c53329284b2b`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 190,080 block forecasts, of which 187,872 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 187,872 | 1,313 | 1,480 | 0.887 | 1,897 | 0.303 | 656 | 0.723 | 34,198 | 0.697 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 39,140 | 1,722 | 1,966 | 0.876 | 2,284 | 0.270 | 861 | 0.776 | 15,552 | 0.809 |
| morning | 23,484 | 1,423 | 1,611 | 0.883 | 1,947 | 0.310 | 712 | 0.707 | 3,196 | 0.584 |
| night | 62,624 | 1,601 | 1,735 | 0.923 | 2,237 | 0.291 | 801 | 0.730 | 14,820 | 0.621 |
| solar | 62,624 | 728 | 873 | 0.833 | 1,054 | 0.334 | 364 | 0.690 | 630 | 0.286 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,728 | 1,306 | 1,477 | 0.884 | 1,889 | 0.301 | 653 | 0.725 | 33,140 | 0.703 |
| 1 | 6,144 | 1,516 | 1,574 | 0.963 | 2,133 | 0.362 | 758 | 0.675 | 1,058 | 0.514 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 32 | 683 | 0.155 | 898 | 0.140 |
