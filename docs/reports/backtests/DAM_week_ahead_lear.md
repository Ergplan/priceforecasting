# Backtest: lear, DAM, week_ahead

Run `cdacf5107d81`. Issues 2024-12-01 to 2026-12-11 (741 issues, 49 refits). 497,952 block forecasts, of which 495,264 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 495,264 | 1,180 | 1,100 | 1.073 | 1,852 | 0.288 | 590 | 0.666 | 94,624 | 0.633 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 103,180 | 1,538 | 1,323 | 1.163 | 2,130 | 0.243 | 769 | 0.708 | 42,796 | 0.764 |
| morning | 61,908 | 1,257 | 1,249 | 1.007 | 1,928 | 0.262 | 629 | 0.649 | 11,249 | 0.559 |
| night | 165,088 | 1,421 | 1,357 | 1.047 | 2,226 | 0.258 | 711 | 0.664 | 38,332 | 0.525 |
| solar | 165,088 | 686 | 649 | 1.058 | 1,054 | 0.354 | 343 | 0.647 | 2,247 | 0.381 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 71,040 | 926 | 1,071 | 0.865 | 1,472 | 0.232 | 463 | 0.716 | 13,533 | 0.697 |
| 3 | 70,944 | 982 | 1,072 | 0.916 | 1,555 | 0.245 | 491 | 0.692 | 13,527 | 0.677 |
| 4 | 70,848 | 1,234 | 1,073 | 1.150 | 1,926 | 0.300 | 617 | 0.665 | 13,524 | 0.622 |
| 5 | 70,752 | 1,246 | 1,074 | 1.161 | 1,945 | 0.302 | 623 | 0.659 | 13,517 | 0.616 |
| 6 | 70,656 | 1,261 | 1,074 | 1.174 | 1,964 | 0.306 | 630 | 0.654 | 13,509 | 0.616 |
| 7 | 70,560 | 1,286 | 1,075 | 1.197 | 1,984 | 0.310 | 643 | 0.644 | 13,507 | 0.614 |
| 8 | 70,464 | 1,329 | 1,265 | 1.050 | 2,039 | 0.319 | 665 | 0.629 | 13,507 | 0.592 |
