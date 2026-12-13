# Backtest: seasonal_naive, GDAM, month_ahead

Run `6bafb32b2773`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 190,080 block forecasts, of which 188,064 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 4 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 188,064 | 1,468 | 1,468 | 1.000 | 2,102 | 0.298 | 734 | 0.801 | 34,686 | 0.598 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 39,180 | 1,835 | 1,835 | 1.000 | 2,293 | 0.268 | 918 | 0.792 | 15,605 | 0.805 |
| morning | 23,508 | 1,561 | 1,561 | 1.000 | 2,230 | 0.299 | 781 | 0.822 | 2,975 | 0.346 |
| night | 62,688 | 1,732 | 1,732 | 1.000 | 2,488 | 0.281 | 866 | 0.774 | 15,798 | 0.453 |
| solar | 62,688 | 939 | 939 | 1.000 | 1,382 | 0.334 | 470 | 0.826 | 308 | 0.000 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,920 | 1,466 | 1,466 | 1.000 | 2,099 | 0.298 | 733 | 0.802 | 33,560 | 0.600 |
| 1 | 6,144 | 1,516 | 1,516 | 1.000 | 2,167 | 0.312 | 758 | 0.790 | 1,126 | 0.552 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 32 | 890 | 0.173 | 890 | 0.148 |
