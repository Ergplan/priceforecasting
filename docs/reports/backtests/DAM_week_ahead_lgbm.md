# Backtest: lgbm, DAM, week_ahead

Run `ca54d98fa5fc`. Issues 2024-12-01 to 2026-12-11 (741 issues, 49 refits). 497,952 block forecasts, of which 495,264 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 495,264 | 1,029 | 1,100 | 0.935 | 1,870 | 0.253 | 515 | 0.633 | 94,624 | 0.839 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 103,180 | 1,196 | 1,323 | 0.904 | 2,099 | 0.194 | 598 | 0.738 | 42,796 | 0.931 |
| morning | 61,908 | 1,214 | 1,249 | 0.972 | 1,993 | 0.256 | 607 | 0.639 | 11,249 | 0.767 |
| night | 165,088 | 1,274 | 1,357 | 0.939 | 2,282 | 0.228 | 637 | 0.605 | 38,332 | 0.769 |
| solar | 165,088 | 610 | 649 | 0.941 | 1,022 | 0.314 | 305 | 0.593 | 2,247 | 0.652 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 71,040 | 859 | 1,071 | 0.803 | 1,631 | 0.221 | 430 | 0.674 | 13,533 | 0.884 |
| 3 | 70,944 | 925 | 1,072 | 0.863 | 1,721 | 0.234 | 462 | 0.650 | 13,527 | 0.871 |
| 4 | 70,848 | 1,054 | 1,073 | 0.982 | 1,902 | 0.258 | 527 | 0.636 | 13,524 | 0.839 |
| 5 | 70,752 | 1,070 | 1,074 | 0.997 | 1,921 | 0.261 | 535 | 0.627 | 13,517 | 0.828 |
| 6 | 70,656 | 1,081 | 1,074 | 1.007 | 1,937 | 0.263 | 540 | 0.621 | 13,509 | 0.824 |
| 7 | 70,560 | 1,093 | 1,075 | 1.017 | 1,954 | 0.264 | 546 | 0.618 | 13,507 | 0.817 |
| 8 | 70,464 | 1,123 | 1,265 | 0.888 | 1,999 | 0.270 | 562 | 0.605 | 13,507 | 0.811 |
