# Backtest: lear, GDAM, day_ahead

Run `2f7f6f7f8f19`. Issues 2024-01-01 to 2026-12-11 (1076 issues, 71 refits). 103,296 block forecasts, of which 103,296 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 103,296 | 547 | 1,007 | 0.543 | 924 | 0.120 | 273 | 0.760 | 19,158 | 0.838 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 21,520 | 755 | 1,234 | 0.612 | 1,138 | 0.113 | 378 | 0.783 | 8,547 | 0.882 |
| morning | 12,912 | 655 | 1,107 | 0.592 | 1,030 | 0.129 | 327 | 0.745 | 2,034 | 0.760 |
| night | 34,432 | 565 | 1,221 | 0.463 | 1,024 | 0.097 | 282 | 0.772 | 8,052 | 0.812 |
| solar | 34,432 | 357 | 615 | 0.581 | 551 | 0.144 | 179 | 0.740 | 525 | 0.832 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 103,296 | 547 | 1,007 | 0.543 | 924 | 0.120 | 273 | 0.760 | 19,158 | 0.838 |
