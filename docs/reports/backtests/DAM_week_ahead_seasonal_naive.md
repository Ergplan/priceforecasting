# Backtest: seasonal_naive, DAM, week_ahead

Run `eabadb1d7db5`. Issues 2024-01-01 to 2026-12-11 (1076 issues, 71 refits). 723,072 block forecasts, of which 720,384 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 720,384 | 1,057 | 1,057 | 1.000 | 1,922 | 0.262 | 528 | 0.802 | 130,333 | 0.742 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 150,080 | 1,327 | 1,327 | 1.000 | 2,287 | 0.218 | 663 | 0.802 | 58,785 | 0.801 |
| morning | 90,048 | 1,125 | 1,125 | 1.000 | 1,889 | 0.251 | 563 | 0.788 | 14,186 | 0.713 |
| night | 240,128 | 1,271 | 1,271 | 1.000 | 2,328 | 0.232 | 636 | 0.794 | 52,689 | 0.686 |
| solar | 240,128 | 649 | 649 | 1.000 | 1,026 | 0.323 | 324 | 0.816 | 4,673 | 0.710 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 103,200 | 1,032 | 1,032 | 1.000 | 1,890 | 0.257 | 516 | 0.803 | 18,702 | 0.746 |
| 3 | 103,104 | 1,032 | 1,032 | 1.000 | 1,890 | 0.257 | 516 | 0.803 | 18,676 | 0.746 |
| 4 | 103,008 | 1,033 | 1,033 | 1.000 | 1,891 | 0.257 | 516 | 0.803 | 18,646 | 0.746 |
| 5 | 102,912 | 1,033 | 1,033 | 1.000 | 1,891 | 0.257 | 517 | 0.803 | 18,616 | 0.745 |
| 6 | 102,816 | 1,034 | 1,034 | 1.000 | 1,892 | 0.257 | 517 | 0.803 | 18,586 | 0.745 |
| 7 | 102,720 | 1,034 | 1,034 | 1.000 | 1,893 | 0.257 | 517 | 0.803 | 18,569 | 0.744 |
| 8 | 102,624 | 1,201 | 1,201 | 1.000 | 2,097 | 0.293 | 601 | 0.799 | 18,538 | 0.720 |
