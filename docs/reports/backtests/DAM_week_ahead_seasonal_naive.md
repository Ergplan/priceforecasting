# Backtest: seasonal_naive, DAM, week_ahead

Run `55521c7798dd`. Issues 2024-12-01 to 2026-12-11 (741 issues, 49 refits). 497,952 block forecasts, of which 495,936 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 495,936 | 1,101 | 1,101 | 1.000 | 2,010 | 0.284 | 550 | 0.776 | 94,771 | 0.723 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 103,320 | 1,324 | 1,324 | 1.000 | 2,323 | 0.218 | 662 | 0.791 | 42,880 | 0.797 |
| morning | 61,992 | 1,250 | 1,250 | 1.000 | 2,069 | 0.279 | 625 | 0.740 | 11,312 | 0.678 |
| night | 165,312 | 1,356 | 1,356 | 1.000 | 2,468 | 0.245 | 678 | 0.773 | 38,332 | 0.665 |
| solar | 165,312 | 649 | 649 | 1.000 | 1,028 | 0.366 | 325 | 0.782 | 2,247 | 0.541 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 71,136 | 1,071 | 1,071 | 1.000 | 1,974 | 0.277 | 535 | 0.778 | 13,554 | 0.729 |
| 3 | 71,040 | 1,072 | 1,072 | 1.000 | 1,975 | 0.278 | 536 | 0.777 | 13,548 | 0.729 |
| 4 | 70,944 | 1,073 | 1,073 | 1.000 | 1,976 | 0.278 | 536 | 0.777 | 13,545 | 0.729 |
| 5 | 70,848 | 1,074 | 1,074 | 1.000 | 1,977 | 0.278 | 537 | 0.777 | 13,538 | 0.729 |
| 6 | 70,752 | 1,074 | 1,074 | 1.000 | 1,978 | 0.278 | 537 | 0.777 | 13,530 | 0.728 |
| 7 | 70,656 | 1,075 | 1,075 | 1.000 | 1,979 | 0.278 | 537 | 0.777 | 13,528 | 0.728 |
| 8 | 70,560 | 1,266 | 1,266 | 1.000 | 2,203 | 0.321 | 633 | 0.765 | 13,528 | 0.691 |
