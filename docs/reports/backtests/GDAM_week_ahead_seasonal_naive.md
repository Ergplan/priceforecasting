# Backtest: seasonal_naive, GDAM, week_ahead

Run `cf7cb84d7a0e`. Issues 2022-04-15 to 2026-12-11 (1702 issues, 113 refits). 1,143,744 block forecasts, of which 1,141,056 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 1,141,056 | 1,204 | 1,204 | 1.000 | 2,075 | 0.225 | 602 | 0.811 | 215,488 | 0.760 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 237,720 | 1,475 | 1,475 | 1.000 | 2,363 | 0.208 | 738 | 0.819 | 92,811 | 0.853 |
| morning | 142,632 | 1,272 | 1,272 | 1.000 | 2,051 | 0.227 | 636 | 0.801 | 22,228 | 0.685 |
| night | 380,352 | 1,359 | 1,359 | 1.000 | 2,364 | 0.215 | 680 | 0.807 | 86,513 | 0.705 |
| solar | 380,352 | 853 | 853 | 1.000 | 1,505 | 0.246 | 427 | 0.815 | 13,936 | 0.596 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 163,296 | 1,175 | 1,175 | 1.000 | 2,041 | 0.220 | 587 | 0.812 | 31,003 | 0.765 |
| 3 | 163,200 | 1,175 | 1,175 | 1.000 | 2,041 | 0.220 | 588 | 0.812 | 30,943 | 0.764 |
| 4 | 163,104 | 1,175 | 1,175 | 1.000 | 2,041 | 0.220 | 588 | 0.812 | 30,868 | 0.764 |
| 5 | 163,008 | 1,176 | 1,176 | 1.000 | 2,042 | 0.220 | 588 | 0.812 | 30,796 | 0.763 |
| 6 | 162,912 | 1,176 | 1,176 | 1.000 | 2,042 | 0.220 | 588 | 0.812 | 30,722 | 0.762 |
| 7 | 162,816 | 1,176 | 1,176 | 1.000 | 2,041 | 0.220 | 588 | 0.812 | 30,626 | 0.761 |
| 8 | 162,720 | 1,375 | 1,375 | 1.000 | 2,267 | 0.255 | 687 | 0.808 | 30,530 | 0.739 |
