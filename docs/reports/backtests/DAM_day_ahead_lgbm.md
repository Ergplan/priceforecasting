# Backtest: lgbm, DAM, day_ahead

Run `c753f30e4a92`. Issues 2024-01-01 to 2026-12-11 (1076 issues, 71 refits). 103,296 block forecasts, of which 103,296 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 103,296 | 485 | 1,031 | 0.470 | 988 | 0.137 | 242 | 0.821 | 18,730 | 0.968 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 21,520 | 649 | 1,297 | 0.500 | 1,327 | 0.112 | 324 | 0.860 | 8,443 | 0.979 |
| morning | 12,912 | 530 | 1,091 | 0.486 | 985 | 0.128 | 265 | 0.835 | 2,054 | 0.968 |
| night | 34,432 | 479 | 1,243 | 0.385 | 1,051 | 0.098 | 239 | 0.818 | 7,527 | 0.956 |
| solar | 34,432 | 371 | 631 | 0.587 | 597 | 0.194 | 185 | 0.793 | 706 | 0.955 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 103,296 | 485 | 1,031 | 0.470 | 988 | 0.137 | 242 | 0.821 | 18,730 | 0.968 |
