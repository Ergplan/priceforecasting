# Backtest: seasonal_naive, DAM, year_ahead

Run `6d2e0386a59d`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 2,312,640 block forecasts, of which 1,903,008 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 1,903,008 | 1,570 | 1,570 | 1.000 | 2,353 | 0.358 | 785 | 0.755 | 352,068 | 0.425 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 396,460 | 2,121 | 2,121 | 1.000 | 2,680 | 0.332 | 1,061 | 0.745 | 161,735 | 0.622 |
| morning | 237,876 | 1,749 | 1,749 | 1.000 | 2,620 | 0.369 | 874 | 0.759 | 37,680 | 0.232 |
| night | 634,336 | 1,829 | 1,829 | 1.000 | 2,751 | 0.342 | 914 | 0.733 | 145,316 | 0.271 |
| solar | 634,336 | 898 | 898 | 1.000 | 1,409 | 0.385 | 449 | 0.781 | 7,337 | 0.133 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,920 | 1,477 | 1,477 | 1.000 | 2,190 | 0.328 | 738 | 0.811 | 33,182 | 0.553 |
| 1 | 182,592 | 1,520 | 1,520 | 1.000 | 2,250 | 0.340 | 760 | 0.796 | 33,676 | 0.540 |
| 2 | 176,928 | 1,561 | 1,561 | 1.000 | 2,304 | 0.351 | 780 | 0.786 | 32,489 | 0.508 |
| 3 | 171,264 | 1,588 | 1,588 | 1.000 | 2,336 | 0.361 | 794 | 0.782 | 30,948 | 0.480 |
| 4 | 165,600 | 1,617 | 1,617 | 1.000 | 2,373 | 0.369 | 809 | 0.781 | 29,741 | 0.451 |
| 5 | 160,032 | 1,603 | 1,603 | 1.000 | 2,379 | 0.368 | 802 | 0.770 | 28,506 | 0.411 |
| 6 | 154,272 | 1,568 | 1,568 | 1.000 | 2,359 | 0.360 | 784 | 0.759 | 27,925 | 0.382 |
| 7 | 148,704 | 1,543 | 1,543 | 1.000 | 2,363 | 0.355 | 771 | 0.743 | 27,089 | 0.374 |
| 8 | 142,944 | 1,533 | 1,533 | 1.000 | 2,358 | 0.353 | 767 | 0.724 | 26,649 | 0.353 |
| 9 | 137,376 | 1,594 | 1,594 | 1.000 | 2,434 | 0.366 | 797 | 0.699 | 26,485 | 0.335 |
| 10 | 131,232 | 1,624 | 1,624 | 1.000 | 2,480 | 0.375 | 812 | 0.680 | 25,629 | 0.311 |
| 11 | 125,664 | 1,642 | 1,642 | 1.000 | 2,497 | 0.382 | 821 | 0.668 | 24,813 | 0.312 |
| 12 | 24,480 | 1,611 | 1,611 | 1.000 | 2,418 | 0.383 | 806 | 0.690 | 4,936 | 0.395 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 66 | 915 | 0.190 | 915 | 0.174 |
| 1 | 64 | 992 | 0.205 | 992 | 0.202 |
| 2 | 58 | 1,038 | 0.217 | 1,038 | 0.204 |
| 3 | 56 | 1,088 | 0.228 | 1,088 | 0.202 |
| 4 | 56 | 1,111 | 0.233 | 1,111 | 0.205 |
| 5 | 54 | 1,080 | 0.224 | 1,080 | 0.205 |
| 6 | 52 | 1,039 | 0.213 | 1,039 | 0.202 |
| 7 | 50 | 978 | 0.195 | 978 | 0.201 |
| 8 | 48 | 1,023 | 0.204 | 1,023 | 0.199 |
| 9 | 46 | 1,101 | 0.220 | 1,101 | 0.201 |
| 10 | 44 | 1,128 | 0.225 | 1,128 | 0.202 |
| 11 | 21 | 1,191 | 0.237 | 1,191 | 0.199 |
