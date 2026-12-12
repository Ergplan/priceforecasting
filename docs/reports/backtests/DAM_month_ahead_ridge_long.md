# Backtest: ridge_long, DAM, month_ahead

Run `be053c2937b3`. Issues 2024-06-16 to 2026-12-01 (60 issues, 66 refits). 172,800 block forecasts, of which 170,784 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 4 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 170,784 | 1,513 | 1,505 | 1.006 | 2,150 | 0.362 | 757 | 0.622 | 30,898 | 0.513 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 35,580 | 1,841 | 1,988 | 0.926 | 2,396 | 0.297 | 920 | 0.662 | 14,454 | 0.685 |
| morning | 21,348 | 1,586 | 1,696 | 0.935 | 2,213 | 0.337 | 793 | 0.581 | 3,206 | 0.335 |
| night | 56,928 | 1,779 | 1,730 | 1.029 | 2,476 | 0.351 | 890 | 0.637 | 12,608 | 0.385 |
| solar | 56,928 | 1,015 | 906 | 1.120 | 1,520 | 0.423 | 508 | 0.596 | 630 | 0.037 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 165,216 | 1,505 | 1,501 | 1.002 | 2,135 | 0.360 | 752 | 0.623 | 29,948 | 0.516 |
| 1 | 5,568 | 1,768 | 1,607 | 1.100 | 2,544 | 0.432 | 884 | 0.589 | 950 | 0.425 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 29 | 903 | 0.203 | 949 | 0.149 |
