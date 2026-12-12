# Backtest: seasonal_naive, GDAM, week_ahead

Run `dd31c2e7bf3d`. Issues 2024-12-01 to 2026-12-11 (741 issues, 49 refits). 497,952 block forecasts, of which 495,264 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 495,264 | 1,054 | 1,054 | 1.000 | 1,881 | 0.236 | 527 | 0.774 | 95,953 | 0.739 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 103,180 | 1,238 | 1,238 | 1.000 | 2,097 | 0.187 | 619 | 0.792 | 43,453 | 0.825 |
| morning | 61,908 | 1,277 | 1,277 | 1.000 | 2,023 | 0.253 | 638 | 0.737 | 10,185 | 0.626 |
| night | 165,088 | 1,284 | 1,284 | 1.000 | 2,326 | 0.207 | 642 | 0.770 | 41,223 | 0.680 |
| solar | 165,088 | 624 | 624 | 1.000 | 957 | 0.289 | 312 | 0.781 | 1,092 | 0.571 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 71,040 | 1,030 | 1,030 | 1.000 | 1,855 | 0.231 | 515 | 0.775 | 13,714 | 0.744 |
| 3 | 70,944 | 1,031 | 1,031 | 1.000 | 1,856 | 0.231 | 515 | 0.775 | 13,714 | 0.743 |
| 4 | 70,848 | 1,032 | 1,032 | 1.000 | 1,857 | 0.231 | 516 | 0.775 | 13,713 | 0.743 |
| 5 | 70,752 | 1,032 | 1,032 | 1.000 | 1,858 | 0.231 | 516 | 0.776 | 13,710 | 0.743 |
| 6 | 70,656 | 1,033 | 1,033 | 1.000 | 1,859 | 0.231 | 517 | 0.776 | 13,704 | 0.741 |
| 7 | 70,560 | 1,034 | 1,034 | 1.000 | 1,860 | 0.231 | 517 | 0.776 | 13,699 | 0.740 |
| 8 | 70,464 | 1,184 | 1,184 | 1.000 | 2,015 | 0.266 | 592 | 0.765 | 13,699 | 0.717 |
