# Backtest: lgbm, DAM, day_ahead

Run `3a019bbd76ec`. Issues 2024-01-01 to 2026-12-11 (1076 issues, 71 refits). 103,296 block forecasts, of which 103,296 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 103,296 | 484 | 1,031 | 0.469 | 987 | 0.136 | 242 | 0.742 | 18,730 | 0.964 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 21,520 | 648 | 1,297 | 0.500 | 1,326 | 0.112 | 324 | 0.810 | 8,443 | 0.975 |
| morning | 12,912 | 530 | 1,091 | 0.485 | 985 | 0.128 | 265 | 0.759 | 2,054 | 0.962 |
| night | 34,432 | 478 | 1,243 | 0.385 | 1,051 | 0.098 | 239 | 0.755 | 7,527 | 0.951 |
| solar | 34,432 | 370 | 631 | 0.587 | 597 | 0.194 | 185 | 0.678 | 706 | 0.960 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 103,296 | 484 | 1,031 | 0.469 | 987 | 0.136 | 242 | 0.742 | 18,730 | 0.964 |
