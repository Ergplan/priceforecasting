# Backtest: seasonal_naive, DAM, day_ahead

Run `305db785ad3a`. Issues 2024-01-01 to 2026-12-11 (1076 issues, 71 refits). 103,296 block forecasts, of which 103,296 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 103,296 | 1,031 | 1,031 | 1.000 | 1,889 | 0.256 | 516 | 0.803 | 18,730 | 0.747 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 21,520 | 1,297 | 1,297 | 1.000 | 2,254 | 0.213 | 648 | 0.802 | 8,443 | 0.802 |
| morning | 12,912 | 1,091 | 1,091 | 1.000 | 1,844 | 0.245 | 546 | 0.789 | 2,054 | 0.726 |
| night | 34,432 | 1,243 | 1,243 | 1.000 | 2,294 | 0.228 | 622 | 0.794 | 7,527 | 0.691 |
| solar | 34,432 | 631 | 631 | 1.000 | 998 | 0.316 | 316 | 0.817 | 706 | 0.738 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 103,296 | 1,031 | 1,031 | 1.000 | 1,889 | 0.256 | 516 | 0.803 | 18,730 | 0.747 |
