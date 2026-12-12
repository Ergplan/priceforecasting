# Backtest: seasonal_naive, GDAM, month_ahead

Run `aae31402f59e`. Issues 2022-05-01 to 2026-12-01 (111 issues, 111 refits). 319,680 block forecasts, of which 317,472 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 317,472 | 1,604 | 1,604 | 1.000 | 2,250 | 0.294 | 802 | 0.794 | 57,555 | 0.651 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 66,140 | 1,889 | 1,889 | 1.000 | 2,407 | 0.264 | 944 | 0.802 | 25,431 | 0.809 |
| morning | 39,684 | 1,743 | 1,743 | 1.000 | 2,402 | 0.300 | 872 | 0.790 | 5,879 | 0.426 |
| night | 105,824 | 1,740 | 1,740 | 1.000 | 2,489 | 0.280 | 870 | 0.797 | 23,180 | 0.570 |
| solar | 105,824 | 1,239 | 1,239 | 1.000 | 1,792 | 0.323 | 619 | 0.787 | 3,065 | 0.391 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 307,008 | 1,604 | 1,604 | 1.000 | 2,250 | 0.293 | 802 | 0.794 | 55,716 | 0.652 |
| 1 | 10,464 | 1,628 | 1,628 | 1.000 | 2,252 | 0.306 | 814 | 0.798 | 1,839 | 0.639 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 55 | 1,008 | 0.184 | 1,008 | 0.136 |
