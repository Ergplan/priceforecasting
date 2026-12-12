# Backtest: seasonal_naive, GDAM, day_ahead

Run `e86dcc402527`. Issues 2024-01-01 to 2026-12-11 (1076 issues, 71 refits). 103,296 block forecasts, of which 103,296 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 103,296 | 1,007 | 1,007 | 1.000 | 1,809 | 0.219 | 504 | 0.797 | 19,158 | 0.754 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 21,520 | 1,234 | 1,234 | 1.000 | 2,063 | 0.187 | 617 | 0.799 | 8,547 | 0.829 |
| morning | 12,912 | 1,107 | 1,107 | 1.000 | 1,829 | 0.221 | 553 | 0.782 | 2,034 | 0.694 |
| night | 34,432 | 1,221 | 1,221 | 1.000 | 2,237 | 0.198 | 610 | 0.789 | 8,052 | 0.688 |
| solar | 34,432 | 615 | 615 | 1.000 | 949 | 0.258 | 307 | 0.808 | 525 | 0.800 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 103,296 | 1,007 | 1,007 | 1.000 | 1,809 | 0.219 | 504 | 0.797 | 19,158 | 0.754 |
