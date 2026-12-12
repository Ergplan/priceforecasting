# Backtest: seasonal_naive, GDAM, week_ahead

Run `650d26430448`. Issues 2024-12-01 to 2026-12-11 (741 issues, 49 refits). 497,952 block forecasts, of which 495,936 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 495,936 | 1,054 | 1,054 | 1.000 | 1,881 | 0.236 | 527 | 0.774 | 96,051 | 0.738 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 103,320 | 1,240 | 1,240 | 1.000 | 2,099 | 0.187 | 620 | 0.792 | 43,495 | 0.825 |
| morning | 61,992 | 1,278 | 1,278 | 1.000 | 2,025 | 0.253 | 639 | 0.737 | 10,241 | 0.627 |
| night | 165,312 | 1,282 | 1,282 | 1.000 | 2,325 | 0.207 | 641 | 0.770 | 41,223 | 0.680 |
| solar | 165,312 | 625 | 625 | 1.000 | 957 | 0.289 | 312 | 0.781 | 1,092 | 0.571 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 71,136 | 1,030 | 1,030 | 1.000 | 1,855 | 0.231 | 515 | 0.775 | 13,728 | 0.744 |
| 3 | 71,040 | 1,031 | 1,031 | 1.000 | 1,856 | 0.231 | 516 | 0.775 | 13,728 | 0.743 |
| 4 | 70,944 | 1,032 | 1,032 | 1.000 | 1,857 | 0.231 | 516 | 0.775 | 13,727 | 0.743 |
| 5 | 70,848 | 1,032 | 1,032 | 1.000 | 1,858 | 0.231 | 516 | 0.776 | 13,724 | 0.742 |
| 6 | 70,752 | 1,033 | 1,033 | 1.000 | 1,859 | 0.231 | 517 | 0.776 | 13,718 | 0.741 |
| 7 | 70,656 | 1,034 | 1,034 | 1.000 | 1,860 | 0.231 | 517 | 0.776 | 13,713 | 0.740 |
| 8 | 70,560 | 1,184 | 1,184 | 1.000 | 2,014 | 0.265 | 592 | 0.766 | 13,713 | 0.717 |
