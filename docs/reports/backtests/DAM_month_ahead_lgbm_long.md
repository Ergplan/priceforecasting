# Backtest: lgbm_long, DAM, month_ahead

Run `a765a76dfa7c`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 190,080 block forecasts, of which 188,064 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 4 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 188,064 | 1,219 | 1,480 | 0.823 | 1,922 | 0.279 | 609 | 0.836 | 34,240 | 0.736 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 39,180 | 1,534 | 1,965 | 0.781 | 2,153 | 0.243 | 767 | 0.844 | 15,576 | 0.862 |
| morning | 23,508 | 1,342 | 1,613 | 0.832 | 2,029 | 0.285 | 671 | 0.845 | 3,214 | 0.546 |
| night | 62,688 | 1,517 | 1,734 | 0.875 | 2,354 | 0.269 | 758 | 0.802 | 14,820 | 0.663 |
| solar | 62,688 | 677 | 873 | 0.775 | 1,051 | 0.309 | 338 | 0.863 | 630 | 0.284 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,920 | 1,213 | 1,477 | 0.821 | 1,915 | 0.277 | 606 | 0.836 | 33,182 | 0.738 |
| 1 | 6,144 | 1,391 | 1,574 | 0.884 | 2,124 | 0.330 | 695 | 0.842 | 1,058 | 0.661 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 32 | 604 | 0.131 | 898 | 0.120 |
