# Backtest: seasonal_naive, GDAM, day_ahead

Run `35b365b98a69`. Issues 2022-04-15 to 2026-12-11 (1702 issues, 113 refits). 163,392 block forecasts, of which 163,392 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 163,392 | 1,175 | 1,175 | 1.000 | 2,042 | 0.220 | 588 | 0.812 | 31,094 | 0.767 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 34,040 | 1,449 | 1,449 | 1.000 | 2,335 | 0.205 | 724 | 0.819 | 13,337 | 0.855 |
| morning | 20,424 | 1,228 | 1,228 | 1.000 | 1,997 | 0.220 | 614 | 0.802 | 3,218 | 0.699 |
| night | 54,464 | 1,330 | 1,330 | 1.000 | 2,332 | 0.210 | 665 | 0.809 | 12,487 | 0.715 |
| solar | 54,464 | 830 | 830 | 1.000 | 1,472 | 0.240 | 415 | 0.815 | 2,052 | 0.613 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 163,392 | 1,175 | 1,175 | 1.000 | 2,042 | 0.220 | 588 | 0.812 | 31,094 | 0.767 |
