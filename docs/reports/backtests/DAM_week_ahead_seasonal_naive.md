# Backtest: seasonal_naive, DAM, week_ahead

Run `6bf890286b96`. Issues 2024-12-01 to 2026-12-11 (741 issues, 49 refits). 497,952 block forecasts, of which 495,264 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 495,264 | 1,100 | 1,100 | 1.000 | 2,010 | 0.284 | 550 | 0.775 | 94,624 | 0.723 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 103,180 | 1,323 | 1,323 | 1.000 | 2,322 | 0.218 | 662 | 0.792 | 42,796 | 0.797 |
| morning | 61,908 | 1,249 | 1,249 | 1.000 | 2,068 | 0.279 | 625 | 0.740 | 11,249 | 0.677 |
| night | 165,088 | 1,357 | 1,357 | 1.000 | 2,469 | 0.245 | 678 | 0.772 | 38,332 | 0.665 |
| solar | 165,088 | 649 | 649 | 1.000 | 1,027 | 0.367 | 324 | 0.782 | 2,247 | 0.541 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 71,040 | 1,071 | 1,071 | 1.000 | 1,974 | 0.278 | 535 | 0.778 | 13,533 | 0.729 |
| 3 | 70,944 | 1,072 | 1,072 | 1.000 | 1,975 | 0.278 | 536 | 0.777 | 13,527 | 0.729 |
| 4 | 70,848 | 1,073 | 1,073 | 1.000 | 1,976 | 0.278 | 536 | 0.777 | 13,524 | 0.729 |
| 5 | 70,752 | 1,074 | 1,074 | 1.000 | 1,977 | 0.278 | 537 | 0.777 | 13,517 | 0.729 |
| 6 | 70,656 | 1,074 | 1,074 | 1.000 | 1,978 | 0.278 | 537 | 0.777 | 13,509 | 0.728 |
| 7 | 70,560 | 1,075 | 1,075 | 1.000 | 1,979 | 0.278 | 537 | 0.777 | 13,507 | 0.728 |
| 8 | 70,464 | 1,265 | 1,265 | 1.000 | 2,202 | 0.321 | 633 | 0.765 | 13,507 | 0.691 |
