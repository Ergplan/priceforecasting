# Backtest: ensemble, GDAM, day_ahead

Run `96c1de91cf02`. Issues 2024-01-01 to 2026-12-11 (1076 issues, 71 refits). 103,296 block forecasts, of which 103,296 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 103,296 | 478 | 1,007 | 0.475 | 856 | 0.110 | 239 | 0.778 | 19,158 | 0.876 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 21,520 | 626 | 1,234 | 0.507 | 1,027 | 0.096 | 313 | 0.799 | 8,547 | 0.921 |
| morning | 12,912 | 580 | 1,107 | 0.525 | 954 | 0.118 | 290 | 0.769 | 2,034 | 0.816 |
| night | 34,432 | 499 | 1,221 | 0.409 | 975 | 0.087 | 250 | 0.792 | 8,052 | 0.842 |
| solar | 34,432 | 327 | 615 | 0.533 | 497 | 0.138 | 164 | 0.753 | 525 | 0.884 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 103,296 | 478 | 1,007 | 0.475 | 856 | 0.110 | 239 | 0.778 | 19,158 | 0.876 |
