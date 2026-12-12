# Backtest: lgbm, GDAM, day_ahead

Run `6b533db20996`. Issues 2024-01-01 to 2026-12-11 (1076 issues, 71 refits). 103,296 block forecasts, of which 103,296 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 103,296 | 443 | 1,007 | 0.440 | 892 | 0.107 | 221 | 0.764 | 19,158 | 0.953 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 21,520 | 536 | 1,234 | 0.434 | 1,058 | 0.086 | 268 | 0.847 | 8,547 | 0.975 |
| morning | 12,912 | 546 | 1,107 | 0.493 | 998 | 0.115 | 273 | 0.778 | 2,034 | 0.932 |
| night | 34,432 | 462 | 1,221 | 0.379 | 1,026 | 0.083 | 231 | 0.783 | 8,052 | 0.934 |
| solar | 34,432 | 326 | 615 | 0.531 | 510 | 0.142 | 163 | 0.688 | 525 | 0.987 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 103,296 | 443 | 1,007 | 0.440 | 892 | 0.107 | 221 | 0.764 | 19,158 | 0.953 |
