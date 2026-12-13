# Backtest: seasonal_curve, DAM, year_ahead

Run `70f03c0f3f92`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 2,312,640 block forecasts, of which 1,903,008 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 1,903,008 | 1,565 | 1,570 | 0.997 | 2,298 | 0.357 | 783 | 0.713 | 352,068 | 0.493 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 396,460 | 2,076 | 2,121 | 0.979 | 2,642 | 0.323 | 1,038 | 0.789 | 161,735 | 0.707 |
| morning | 237,876 | 1,760 | 1,749 | 1.006 | 2,537 | 0.375 | 880 | 0.695 | 37,680 | 0.314 |
| night | 634,336 | 1,861 | 1,829 | 1.018 | 2,711 | 0.346 | 931 | 0.696 | 145,316 | 0.317 |
| solar | 634,336 | 877 | 898 | 0.977 | 1,312 | 0.382 | 439 | 0.690 | 7,337 | 0.152 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,920 | 1,323 | 1,477 | 0.896 | 1,918 | 0.303 | 662 | 0.796 | 33,182 | 0.733 |
| 1 | 182,592 | 1,485 | 1,520 | 0.977 | 2,144 | 0.336 | 743 | 0.756 | 33,676 | 0.591 |
| 2 | 176,928 | 1,531 | 1,561 | 0.981 | 2,230 | 0.343 | 766 | 0.722 | 32,489 | 0.523 |
| 3 | 171,264 | 1,574 | 1,588 | 0.991 | 2,290 | 0.357 | 787 | 0.724 | 30,948 | 0.480 |
| 4 | 165,600 | 1,607 | 1,617 | 0.994 | 2,333 | 0.367 | 804 | 0.727 | 29,741 | 0.496 |
| 5 | 160,032 | 1,606 | 1,603 | 1.002 | 2,353 | 0.366 | 803 | 0.719 | 28,506 | 0.475 |
| 6 | 154,272 | 1,576 | 1,568 | 1.005 | 2,338 | 0.359 | 788 | 0.716 | 27,925 | 0.459 |
| 7 | 148,704 | 1,555 | 1,543 | 1.008 | 2,330 | 0.356 | 777 | 0.713 | 27,089 | 0.431 |
| 8 | 142,944 | 1,576 | 1,533 | 1.028 | 2,346 | 0.361 | 788 | 0.687 | 26,649 | 0.448 |
| 9 | 137,376 | 1,630 | 1,594 | 1.023 | 2,406 | 0.371 | 815 | 0.677 | 26,485 | 0.405 |
| 10 | 131,232 | 1,667 | 1,624 | 1.027 | 2,453 | 0.381 | 833 | 0.656 | 25,629 | 0.397 |
| 11 | 125,664 | 1,724 | 1,642 | 1.050 | 2,513 | 0.397 | 862 | 0.627 | 24,813 | 0.392 |
| 12 | 24,480 | 1,811 | 1,611 | 1.124 | 2,584 | 0.420 | 906 | 0.626 | 4,936 | 0.419 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 66 | 769 | 0.171 | 915 | 0.167 |
| 1 | 64 | 915 | 0.197 | 992 | 0.213 |
| 2 | 58 | 981 | 0.212 | 1,038 | 0.222 |
| 3 | 56 | 1,074 | 0.232 | 1,088 | 0.214 |
| 4 | 56 | 1,089 | 0.235 | 1,111 | 0.214 |
| 5 | 54 | 1,049 | 0.223 | 1,080 | 0.216 |
| 6 | 52 | 991 | 0.208 | 1,039 | 0.215 |
| 7 | 50 | 942 | 0.193 | 978 | 0.216 |
| 8 | 48 | 1,014 | 0.210 | 1,023 | 0.215 |
| 9 | 46 | 1,041 | 0.215 | 1,101 | 0.216 |
| 10 | 44 | 1,097 | 0.225 | 1,128 | 0.221 |
| 11 | 21 | 1,177 | 0.240 | 1,191 | 0.225 |
