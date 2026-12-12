# Backtest: lgbm_long, GDAM, month_ahead

Run `52e49194913d`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 190,080 block forecasts, of which 188,064 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 4 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 188,064 | 1,190 | 1,468 | 0.811 | 1,809 | 0.247 | 595 | 0.644 | 34,686 | 0.554 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 39,180 | 1,512 | 1,835 | 0.824 | 2,042 | 0.223 | 756 | 0.661 | 15,605 | 0.696 |
| morning | 23,508 | 1,285 | 1,561 | 0.823 | 1,887 | 0.251 | 642 | 0.655 | 2,975 | 0.374 |
| night | 62,688 | 1,485 | 1,732 | 0.858 | 2,222 | 0.239 | 743 | 0.628 | 15,798 | 0.457 |
| solar | 62,688 | 659 | 939 | 0.702 | 966 | 0.268 | 329 | 0.643 | 308 | 0.091 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,920 | 1,185 | 1,466 | 0.808 | 1,803 | 0.246 | 593 | 0.644 | 33,560 | 0.556 |
| 1 | 6,144 | 1,337 | 1,516 | 0.882 | 1,952 | 0.277 | 669 | 0.619 | 1,126 | 0.490 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 32 | 604 | 0.119 | 890 | 0.112 |
