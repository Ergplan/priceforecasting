# Backtest: lgbm, GDAM, day_ahead

Run `9852db17ad0b`. Issues 2024-01-01 to 2026-12-11 (1076 issues, 71 refits). 103,296 block forecasts, of which 103,296 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 103,296 | 444 | 1,007 | 0.441 | 892 | 0.107 | 222 | 0.826 | 19,158 | 0.956 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 21,520 | 536 | 1,234 | 0.435 | 1,058 | 0.086 | 268 | 0.871 | 8,547 | 0.977 |
| morning | 12,912 | 547 | 1,107 | 0.494 | 999 | 0.115 | 274 | 0.841 | 2,034 | 0.935 |
| night | 34,432 | 463 | 1,221 | 0.379 | 1,026 | 0.083 | 231 | 0.819 | 8,052 | 0.937 |
| solar | 34,432 | 328 | 615 | 0.534 | 511 | 0.142 | 164 | 0.800 | 525 | 0.989 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 103,296 | 444 | 1,007 | 0.441 | 892 | 0.107 | 222 | 0.826 | 19,158 | 0.956 |
