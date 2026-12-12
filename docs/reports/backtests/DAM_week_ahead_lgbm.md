# Backtest: lgbm, DAM, week_ahead

Run `347baad69bc4`. Issues 2024-12-01 to 2026-12-11 (741 issues, 49 refits). 497,952 block forecasts, of which 495,936 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 495,936 | 1,031 | 1,101 | 0.937 | 1,872 | 0.253 | 515 | 0.781 | 94,771 | 0.879 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 103,320 | 1,199 | 1,324 | 0.905 | 2,103 | 0.195 | 600 | 0.829 | 42,880 | 0.954 |
| morning | 61,992 | 1,218 | 1,250 | 0.975 | 2,000 | 0.257 | 609 | 0.787 | 11,312 | 0.847 |
| night | 165,312 | 1,274 | 1,356 | 0.939 | 2,281 | 0.228 | 637 | 0.752 | 38,332 | 0.813 |
| solar | 165,312 | 612 | 649 | 0.943 | 1,023 | 0.314 | 306 | 0.776 | 2,247 | 0.727 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 71,136 | 862 | 1,071 | 0.805 | 1,632 | 0.221 | 431 | 0.803 | 13,554 | 0.924 |
| 3 | 71,040 | 927 | 1,072 | 0.864 | 1,723 | 0.235 | 463 | 0.784 | 13,548 | 0.914 |
| 4 | 70,944 | 1,056 | 1,073 | 0.984 | 1,904 | 0.258 | 528 | 0.787 | 13,545 | 0.878 |
| 5 | 70,848 | 1,072 | 1,074 | 0.998 | 1,923 | 0.261 | 536 | 0.780 | 13,538 | 0.868 |
| 6 | 70,752 | 1,083 | 1,074 | 1.008 | 1,938 | 0.263 | 541 | 0.776 | 13,530 | 0.862 |
| 7 | 70,656 | 1,094 | 1,075 | 1.018 | 1,955 | 0.265 | 547 | 0.772 | 13,528 | 0.856 |
| 8 | 70,560 | 1,125 | 1,266 | 0.888 | 2,000 | 0.271 | 562 | 0.761 | 13,528 | 0.850 |
