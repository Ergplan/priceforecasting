# Backtest: lear, DAM, day_ahead

Run `45b1a52eaf8a`. Issues 2024-01-01 to 2026-12-11 (1076 issues, 71 refits). 103,296 block forecasts, of which 103,296 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 103,296 | 616 | 1,031 | 0.597 | 1,042 | 0.156 | 308 | 0.767 | 18,730 | 0.798 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 21,520 | 971 | 1,297 | 0.749 | 1,432 | 0.155 | 485 | 0.775 | 8,443 | 0.847 |
| morning | 12,912 | 621 | 1,091 | 0.569 | 1,013 | 0.141 | 311 | 0.758 | 2,054 | 0.789 |
| night | 34,432 | 606 | 1,243 | 0.488 | 1,108 | 0.114 | 303 | 0.774 | 7,527 | 0.746 |
| solar | 34,432 | 400 | 631 | 0.634 | 601 | 0.203 | 200 | 0.760 | 706 | 0.797 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 103,296 | 616 | 1,031 | 0.597 | 1,042 | 0.156 | 308 | 0.767 | 18,730 | 0.798 |
