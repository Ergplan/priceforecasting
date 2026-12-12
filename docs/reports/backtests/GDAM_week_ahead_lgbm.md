# Backtest: lgbm, GDAM, week_ahead

Run `4958e9ff7457`. Issues 2024-12-01 to 2026-12-11 (741 issues, 49 refits). 497,952 block forecasts, of which 495,936 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 495,936 | 962 | 1,054 | 0.912 | 1,679 | 0.212 | 481 | 0.780 | 96,051 | 0.897 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 103,320 | 1,111 | 1,240 | 0.896 | 1,859 | 0.166 | 555 | 0.832 | 43,495 | 0.958 |
| morning | 61,992 | 1,157 | 1,278 | 0.905 | 1,813 | 0.227 | 578 | 0.784 | 10,241 | 0.826 |
| night | 165,312 | 1,169 | 1,282 | 0.912 | 2,060 | 0.188 | 584 | 0.764 | 41,223 | 0.853 |
| solar | 165,312 | 588 | 625 | 0.940 | 907 | 0.258 | 294 | 0.762 | 1,092 | 0.766 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 71,136 | 746 | 1,030 | 0.724 | 1,369 | 0.171 | 373 | 0.816 | 13,728 | 0.939 |
| 3 | 71,040 | 822 | 1,031 | 0.797 | 1,483 | 0.187 | 411 | 0.790 | 13,728 | 0.921 |
| 4 | 70,944 | 1,006 | 1,032 | 0.975 | 1,740 | 0.219 | 503 | 0.780 | 13,727 | 0.892 |
| 5 | 70,848 | 1,021 | 1,032 | 0.989 | 1,753 | 0.222 | 511 | 0.775 | 13,724 | 0.887 |
| 6 | 70,752 | 1,028 | 1,033 | 0.994 | 1,762 | 0.224 | 514 | 0.773 | 13,718 | 0.886 |
| 7 | 70,656 | 1,040 | 1,034 | 1.005 | 1,779 | 0.226 | 520 | 0.770 | 13,713 | 0.880 |
| 8 | 70,560 | 1,070 | 1,184 | 0.903 | 1,815 | 0.233 | 535 | 0.756 | 13,713 | 0.872 |
