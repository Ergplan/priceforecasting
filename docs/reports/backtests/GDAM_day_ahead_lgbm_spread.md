# Backtest: lgbm_spread, GDAM, day_ahead

Run `94d3a78d02e5`. Issues 2024-01-01 to 2026-12-11 (1076 issues, 71 refits). 103,296 block forecasts, of which 103,296 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 103,296 | 469 | 1,007 | 0.465 | 920 | 0.113 | 234 | 0.825 | 19,158 | 0.947 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 21,520 | 571 | 1,234 | 0.463 | 1,105 | 0.092 | 285 | 0.875 | 8,547 | 0.968 |
| morning | 12,912 | 585 | 1,107 | 0.529 | 1,044 | 0.123 | 293 | 0.826 | 2,034 | 0.914 |
| night | 34,432 | 481 | 1,221 | 0.394 | 1,041 | 0.087 | 240 | 0.835 | 8,052 | 0.930 |
| solar | 34,432 | 349 | 615 | 0.567 | 535 | 0.148 | 174 | 0.782 | 525 | 0.983 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 103,296 | 469 | 1,007 | 0.465 | 920 | 0.113 | 234 | 0.825 | 19,158 | 0.947 |
