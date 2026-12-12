# Backtest: lear, GDAM, week_ahead

Run `2af8410c0039`. Issues 2024-12-01 to 2026-12-11 (741 issues, 49 refits). 497,952 block forecasts, of which 495,264 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 495,264 | 1,052 | 1,054 | 0.998 | 1,637 | 0.228 | 526 | 0.683 | 95,953 | 0.665 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 103,180 | 1,309 | 1,238 | 1.057 | 1,808 | 0.192 | 655 | 0.714 | 43,453 | 0.801 |
| morning | 61,908 | 1,221 | 1,277 | 0.956 | 1,809 | 0.233 | 610 | 0.668 | 10,185 | 0.546 |
| night | 165,088 | 1,274 | 1,284 | 0.993 | 1,982 | 0.206 | 637 | 0.690 | 41,223 | 0.561 |
| solar | 165,088 | 606 | 624 | 0.970 | 917 | 0.272 | 303 | 0.661 | 1,092 | 0.264 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 71,040 | 791 | 1,030 | 0.768 | 1,243 | 0.175 | 395 | 0.734 | 13,714 | 0.753 |
| 3 | 70,944 | 860 | 1,031 | 0.834 | 1,355 | 0.190 | 430 | 0.705 | 13,714 | 0.725 |
| 4 | 70,848 | 1,111 | 1,032 | 1.077 | 1,714 | 0.240 | 556 | 0.677 | 13,713 | 0.644 |
| 5 | 70,752 | 1,123 | 1,032 | 1.088 | 1,734 | 0.243 | 562 | 0.674 | 13,710 | 0.637 |
| 6 | 70,656 | 1,135 | 1,033 | 1.099 | 1,749 | 0.245 | 568 | 0.670 | 13,704 | 0.639 |
| 7 | 70,560 | 1,153 | 1,034 | 1.115 | 1,763 | 0.249 | 576 | 0.666 | 13,699 | 0.637 |
| 8 | 70,464 | 1,193 | 1,184 | 1.007 | 1,808 | 0.257 | 596 | 0.652 | 13,699 | 0.619 |
