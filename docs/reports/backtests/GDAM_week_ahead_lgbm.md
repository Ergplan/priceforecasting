# Backtest: lgbm, GDAM, week_ahead

Run `2ef45d4a4ddd`. Issues 2024-12-01 to 2026-12-11 (741 issues, 49 refits). 497,952 block forecasts, of which 495,264 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 495,264 | 960 | 1,054 | 0.912 | 1,679 | 0.211 | 480 | 0.650 | 95,953 | 0.859 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 103,180 | 1,110 | 1,238 | 0.896 | 1,859 | 0.166 | 555 | 0.767 | 43,453 | 0.936 |
| morning | 61,908 | 1,153 | 1,277 | 0.904 | 1,811 | 0.226 | 577 | 0.663 | 10,185 | 0.770 |
| night | 165,088 | 1,169 | 1,284 | 0.910 | 2,061 | 0.188 | 584 | 0.643 | 41,223 | 0.803 |
| solar | 165,088 | 586 | 624 | 0.939 | 906 | 0.258 | 293 | 0.579 | 1,092 | 0.723 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 71,040 | 744 | 1,030 | 0.723 | 1,368 | 0.171 | 372 | 0.715 | 13,714 | 0.910 |
| 3 | 70,944 | 821 | 1,031 | 0.796 | 1,483 | 0.186 | 410 | 0.685 | 13,714 | 0.891 |
| 4 | 70,848 | 1,006 | 1,032 | 0.975 | 1,741 | 0.219 | 503 | 0.647 | 13,713 | 0.856 |
| 5 | 70,752 | 1,020 | 1,032 | 0.988 | 1,754 | 0.222 | 510 | 0.637 | 13,710 | 0.849 |
| 6 | 70,656 | 1,027 | 1,033 | 0.994 | 1,762 | 0.224 | 513 | 0.631 | 13,704 | 0.845 |
| 7 | 70,560 | 1,039 | 1,034 | 1.005 | 1,779 | 0.226 | 519 | 0.627 | 13,699 | 0.837 |
| 8 | 70,464 | 1,068 | 1,184 | 0.902 | 1,815 | 0.232 | 534 | 0.608 | 13,699 | 0.824 |
