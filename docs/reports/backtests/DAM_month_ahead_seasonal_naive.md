# Backtest: seasonal_naive, DAM, month_ahead

Run `6bb799fcda31`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 190,080 block forecasts, of which 187,872 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 187,872 | 1,480 | 1,480 | 1.000 | 2,194 | 0.330 | 740 | 0.811 | 34,198 | 0.552 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 39,140 | 1,966 | 1,966 | 1.000 | 2,497 | 0.306 | 983 | 0.804 | 15,552 | 0.745 |
| morning | 23,484 | 1,611 | 1,611 | 1.000 | 2,397 | 0.337 | 806 | 0.819 | 3,196 | 0.278 |
| night | 62,624 | 1,735 | 1,735 | 1.000 | 2,570 | 0.312 | 867 | 0.771 | 14,820 | 0.432 |
| solar | 62,624 | 873 | 873 | 1.000 | 1,338 | 0.360 | 437 | 0.852 | 630 | 0.000 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,728 | 1,477 | 1,477 | 1.000 | 2,190 | 0.328 | 739 | 0.811 | 33,140 | 0.552 |
| 1 | 6,144 | 1,574 | 1,574 | 1.000 | 2,306 | 0.369 | 787 | 0.794 | 1,058 | 0.534 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 32 | 898 | 0.186 | 898 | 0.158 |
