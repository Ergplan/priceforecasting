# Backtest: seasonal_curve, GDAM, month_ahead

Run `707dd0ff9109`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 190,080 block forecasts, of which 187,872 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 187,872 | 1,242 | 1,468 | 0.846 | 1,751 | 0.261 | 621 | 0.736 | 34,658 | 0.729 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 39,140 | 1,538 | 1,836 | 0.838 | 2,034 | 0.225 | 769 | 0.805 | 15,593 | 0.851 |
| morning | 23,484 | 1,338 | 1,560 | 0.858 | 1,801 | 0.265 | 669 | 0.721 | 2,959 | 0.553 |
| night | 62,624 | 1,544 | 1,733 | 0.891 | 2,100 | 0.253 | 772 | 0.733 | 15,798 | 0.653 |
| solar | 62,624 | 717 | 939 | 0.764 | 994 | 0.292 | 359 | 0.703 | 308 | 0.185 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,728 | 1,237 | 1,467 | 0.843 | 1,745 | 0.260 | 618 | 0.737 | 33,532 | 0.735 |
| 1 | 6,144 | 1,393 | 1,516 | 0.919 | 1,934 | 0.295 | 696 | 0.702 | 1,126 | 0.571 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 32 | 596 | 0.124 | 890 | 0.119 |
