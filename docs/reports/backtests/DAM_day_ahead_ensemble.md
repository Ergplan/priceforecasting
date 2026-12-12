# Backtest: ensemble, DAM, day_ahead

Run `ff297d0236a4`. Issues 2024-01-01 to 2026-12-11 (1076 issues, 71 refits). 103,296 block forecasts, of which 103,296 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 103,296 | 529 | 1,031 | 0.513 | 944 | 0.140 | 265 | 0.775 | 18,730 | 0.849 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 21,520 | 782 | 1,297 | 0.603 | 1,265 | 0.128 | 391 | 0.782 | 8,443 | 0.887 |
| morning | 12,912 | 554 | 1,091 | 0.507 | 938 | 0.129 | 277 | 0.771 | 2,054 | 0.847 |
| night | 34,432 | 525 | 1,243 | 0.422 | 1,009 | 0.102 | 263 | 0.773 | 7,527 | 0.807 |
| solar | 34,432 | 366 | 631 | 0.580 | 570 | 0.191 | 183 | 0.772 | 706 | 0.850 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 103,296 | 529 | 1,031 | 0.513 | 944 | 0.140 | 265 | 0.775 | 18,730 | 0.849 |
