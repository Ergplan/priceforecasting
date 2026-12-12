# Backtest: ensemble, GDAM, week_ahead

Run `7e19442c695f`. Issues 2024-12-01 to 2026-12-11 (741 issues, 49 refits). 497,952 block forecasts, of which 495,264 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 495,264 | 978 | 1,054 | 0.928 | 1,576 | 0.212 | 489 | 0.672 | 95,953 | 0.705 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 103,180 | 1,179 | 1,238 | 0.952 | 1,721 | 0.172 | 589 | 0.710 | 43,453 | 0.849 |
| morning | 61,908 | 1,154 | 1,277 | 0.904 | 1,737 | 0.223 | 577 | 0.666 | 10,185 | 0.582 |
| night | 165,088 | 1,192 | 1,284 | 0.928 | 1,922 | 0.190 | 596 | 0.662 | 41,223 | 0.594 |
| solar | 165,088 | 573 | 624 | 0.918 | 879 | 0.255 | 287 | 0.660 | 1,092 | 0.308 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 71,040 | 745 | 1,030 | 0.723 | 1,235 | 0.167 | 372 | 0.730 | 13,714 | 0.806 |
| 3 | 70,944 | 819 | 1,031 | 0.794 | 1,355 | 0.183 | 409 | 0.698 | 13,714 | 0.774 |
| 4 | 70,848 | 1,030 | 1,032 | 0.998 | 1,639 | 0.222 | 515 | 0.666 | 13,713 | 0.683 |
| 5 | 70,752 | 1,042 | 1,032 | 1.010 | 1,657 | 0.224 | 521 | 0.661 | 13,710 | 0.678 |
| 6 | 70,656 | 1,050 | 1,033 | 1.016 | 1,669 | 0.226 | 525 | 0.659 | 13,704 | 0.674 |
| 7 | 70,560 | 1,063 | 1,034 | 1.028 | 1,683 | 0.228 | 532 | 0.653 | 13,699 | 0.667 |
| 8 | 70,464 | 1,100 | 1,184 | 0.929 | 1,726 | 0.236 | 550 | 0.633 | 13,699 | 0.653 |
