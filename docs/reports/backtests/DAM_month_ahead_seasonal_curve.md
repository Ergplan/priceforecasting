# Backtest: seasonal_curve, DAM, month_ahead

Run `41bac8ba466d`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 190,080 block forecasts, of which 188,064 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 4 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 188,064 | 1,313 | 1,480 | 0.887 | 1,897 | 0.303 | 656 | 0.723 | 34,240 | 0.697 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 39,180 | 1,721 | 1,965 | 0.876 | 2,284 | 0.269 | 861 | 0.777 | 15,576 | 0.809 |
| morning | 23,508 | 1,425 | 1,613 | 0.884 | 1,950 | 0.310 | 713 | 0.707 | 3,214 | 0.585 |
| night | 62,688 | 1,600 | 1,734 | 0.923 | 2,236 | 0.291 | 800 | 0.730 | 14,820 | 0.621 |
| solar | 62,688 | 728 | 873 | 0.833 | 1,054 | 0.334 | 364 | 0.690 | 630 | 0.286 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,920 | 1,306 | 1,477 | 0.884 | 1,889 | 0.301 | 653 | 0.725 | 33,182 | 0.703 |
| 1 | 6,144 | 1,516 | 1,574 | 0.963 | 2,133 | 0.362 | 758 | 0.675 | 1,058 | 0.514 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 32 | 683 | 0.155 | 898 | 0.140 |
