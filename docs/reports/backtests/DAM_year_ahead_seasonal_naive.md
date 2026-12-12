# Backtest: seasonal_naive, DAM, year_ahead

Run `307f40adf855`. Issues 2024-01-01 to 2026-12-01 (71 issues, 71 refits). 2,487,840 block forecasts, of which 2,075,904 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 2,075,904 | 1,572 | 1,572 | 1.000 | 2,331 | 0.356 | 786 | 0.690 | 376,991 | 0.447 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 432,480 | 2,098 | 2,098 | 1.000 | 2,651 | 0.329 | 1,049 | 0.717 | 173,293 | 0.634 |
| morning | 259,488 | 1,738 | 1,738 | 1.000 | 2,584 | 0.366 | 869 | 0.671 | 39,718 | 0.225 |
| night | 691,968 | 1,812 | 1,812 | 1.000 | 2,704 | 0.340 | 906 | 0.657 | 155,571 | 0.311 |
| solar | 691,968 | 940 | 940 | 1.000 | 1,447 | 0.386 | 470 | 0.712 | 8,409 | 0.174 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 195,648 | 1,477 | 1,477 | 1.000 | 2,173 | 0.325 | 739 | 0.788 | 35,416 | 0.603 |
| 1 | 196,800 | 1,530 | 1,530 | 1.000 | 2,236 | 0.339 | 765 | 0.769 | 34,822 | 0.561 |
| 2 | 191,136 | 1,545 | 1,545 | 1.000 | 2,266 | 0.344 | 772 | 0.751 | 34,453 | 0.537 |
| 3 | 185,472 | 1,553 | 1,553 | 1.000 | 2,284 | 0.349 | 776 | 0.738 | 34,053 | 0.518 |
| 4 | 179,904 | 1,572 | 1,572 | 1.000 | 2,313 | 0.357 | 786 | 0.721 | 33,145 | 0.478 |
| 5 | 174,240 | 1,596 | 1,596 | 1.000 | 2,355 | 0.364 | 798 | 0.706 | 31,817 | 0.443 |
| 6 | 168,480 | 1,623 | 1,623 | 1.000 | 2,386 | 0.371 | 812 | 0.674 | 30,322 | 0.406 |
| 7 | 162,912 | 1,636 | 1,636 | 1.000 | 2,411 | 0.373 | 818 | 0.646 | 29,055 | 0.382 |
| 8 | 157,152 | 1,597 | 1,597 | 1.000 | 2,376 | 0.366 | 799 | 0.633 | 27,887 | 0.362 |
| 9 | 151,584 | 1,600 | 1,600 | 1.000 | 2,405 | 0.368 | 800 | 0.607 | 27,314 | 0.314 |
| 10 | 145,440 | 1,575 | 1,575 | 1.000 | 2,409 | 0.364 | 788 | 0.586 | 26,867 | 0.323 |
| 11 | 139,872 | 1,597 | 1,597 | 1.000 | 2,435 | 0.368 | 798 | 0.542 | 26,540 | 0.325 |
| 12 | 27,264 | 1,564 | 1,564 | 1.000 | 2,364 | 0.366 | 782 | 0.784 | 5,300 | 0.400 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 72 | 953 | 0.201 | 953 | 0.172 |
| 1 | 68 | 989 | 0.206 | 989 | 0.197 |
| 2 | 63 | 1,006 | 0.211 | 1,006 | 0.200 |
| 3 | 61 | 1,022 | 0.213 | 1,022 | 0.196 |
| 4 | 61 | 1,045 | 0.218 | 1,045 | 0.200 |
| 5 | 59 | 1,092 | 0.229 | 1,092 | 0.202 |
| 6 | 57 | 1,119 | 0.234 | 1,119 | 0.204 |
| 7 | 55 | 1,103 | 0.230 | 1,103 | 0.206 |
| 8 | 53 | 1,087 | 0.226 | 1,087 | 0.201 |
| 9 | 51 | 1,096 | 0.226 | 1,096 | 0.198 |
| 10 | 49 | 1,110 | 0.226 | 1,110 | 0.197 |
| 11 | 24 | 1,150 | 0.233 | 1,150 | 0.194 |
