# Backtest: long_ensemble, GDAM, month_ahead

Run `9026ce8e6f71`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 190,080 block forecasts, of which 188,064 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 4 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 188,064 | 1,185 | 1,468 | 0.807 | 1,727 | 0.246 | 592 | 0.834 | 34,686 | 0.723 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 39,180 | 1,493 | 1,835 | 0.814 | 1,969 | 0.218 | 747 | 0.831 | 15,605 | 0.842 |
| morning | 23,508 | 1,266 | 1,561 | 0.811 | 1,783 | 0.249 | 633 | 0.844 | 2,975 | 0.531 |
| night | 62,688 | 1,484 | 1,732 | 0.857 | 2,105 | 0.239 | 742 | 0.794 | 15,798 | 0.652 |
| solar | 62,688 | 662 | 939 | 0.705 | 946 | 0.270 | 331 | 0.871 | 308 | 0.179 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,920 | 1,180 | 1,466 | 0.805 | 1,720 | 0.245 | 590 | 0.834 | 33,560 | 0.724 |
| 1 | 6,144 | 1,331 | 1,516 | 0.878 | 1,898 | 0.277 | 665 | 0.832 | 1,126 | 0.676 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 32 | 576 | 0.116 | 890 | 0.107 |
