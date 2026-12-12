# Backtest: seasonal_curve, DAM, year_ahead

Run `47cf35e54afe`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 2,312,640 block forecasts, of which 1,900,704 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 1,900,704 | 1,565 | 1,569 | 0.997 | 2,298 | 0.357 | 782 | 0.635 | 351,564 | 0.435 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 395,980 | 2,075 | 2,121 | 0.978 | 2,641 | 0.322 | 1,038 | 0.717 | 161,447 | 0.656 |
| morning | 237,588 | 1,757 | 1,745 | 1.006 | 2,533 | 0.375 | 878 | 0.627 | 37,464 | 0.259 |
| night | 633,568 | 1,862 | 1,829 | 1.018 | 2,712 | 0.346 | 931 | 0.634 | 145,316 | 0.250 |
| solar | 633,568 | 877 | 898 | 0.976 | 1,312 | 0.382 | 438 | 0.588 | 7,337 | 0.111 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,728 | 1,324 | 1,477 | 0.896 | 1,919 | 0.303 | 662 | 0.726 | 33,140 | 0.665 |
| 1 | 182,400 | 1,485 | 1,520 | 0.977 | 2,144 | 0.336 | 743 | 0.700 | 33,634 | 0.554 |
| 2 | 176,736 | 1,532 | 1,561 | 0.981 | 2,230 | 0.343 | 766 | 0.680 | 32,447 | 0.460 |
| 3 | 171,072 | 1,574 | 1,588 | 0.991 | 2,290 | 0.357 | 787 | 0.656 | 30,906 | 0.428 |
| 4 | 165,504 | 1,607 | 1,617 | 0.994 | 2,333 | 0.367 | 803 | 0.641 | 29,720 | 0.432 |
| 5 | 159,840 | 1,606 | 1,603 | 1.002 | 2,353 | 0.366 | 803 | 0.618 | 28,464 | 0.410 |
| 6 | 154,080 | 1,575 | 1,567 | 1.005 | 2,337 | 0.358 | 787 | 0.629 | 27,883 | 0.385 |
| 7 | 148,512 | 1,554 | 1,542 | 1.008 | 2,328 | 0.356 | 777 | 0.620 | 27,047 | 0.372 |
| 8 | 142,752 | 1,575 | 1,532 | 1.028 | 2,345 | 0.361 | 787 | 0.589 | 26,607 | 0.373 |
| 9 | 137,184 | 1,629 | 1,593 | 1.023 | 2,405 | 0.371 | 815 | 0.572 | 26,443 | 0.346 |
| 10 | 131,040 | 1,666 | 1,623 | 1.026 | 2,452 | 0.381 | 833 | 0.573 | 25,587 | 0.342 |
| 11 | 125,472 | 1,723 | 1,641 | 1.050 | 2,512 | 0.397 | 862 | 0.563 | 24,771 | 0.376 |
| 12 | 24,384 | 1,808 | 1,608 | 1.124 | 2,581 | 0.420 | 904 | 0.553 | 4,915 | 0.296 |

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
