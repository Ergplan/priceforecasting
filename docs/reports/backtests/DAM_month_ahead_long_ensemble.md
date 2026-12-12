# Backtest: long_ensemble, DAM, month_ahead

Run `0a89459a922a`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 190,080 block forecasts, of which 188,064 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 4 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 188,064 | 1,232 | 1,480 | 0.832 | 1,843 | 0.282 | 616 | 0.693 | 34,240 | 0.593 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 39,180 | 1,591 | 1,965 | 0.810 | 2,132 | 0.249 | 795 | 0.700 | 15,576 | 0.728 |
| morning | 23,508 | 1,331 | 1,613 | 0.825 | 1,913 | 0.286 | 665 | 0.695 | 3,214 | 0.436 |
| night | 62,688 | 1,530 | 1,734 | 0.882 | 2,228 | 0.274 | 765 | 0.675 | 14,820 | 0.504 |
| solar | 62,688 | 672 | 873 | 0.770 | 1,008 | 0.310 | 336 | 0.706 | 630 | 0.162 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,920 | 1,225 | 1,477 | 0.830 | 1,835 | 0.280 | 613 | 0.695 | 33,182 | 0.597 |
| 1 | 6,144 | 1,424 | 1,574 | 0.905 | 2,076 | 0.338 | 712 | 0.641 | 1,058 | 0.467 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 32 | 587 | 0.131 | 898 | 0.120 |
