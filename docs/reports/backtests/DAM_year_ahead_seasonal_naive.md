# Backtest: seasonal_naive, DAM, year_ahead

Run `7423c903f39a`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 2,312,640 block forecasts, of which 1,900,704 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 1,900,704 | 1,569 | 1,569 | 1.000 | 2,353 | 0.358 | 785 | 0.755 | 351,564 | 0.425 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 395,980 | 2,121 | 2,121 | 1.000 | 2,680 | 0.332 | 1,061 | 0.745 | 161,447 | 0.622 |
| morning | 237,588 | 1,745 | 1,745 | 1.000 | 2,616 | 0.369 | 873 | 0.760 | 37,464 | 0.231 |
| night | 633,568 | 1,829 | 1,829 | 1.000 | 2,752 | 0.342 | 915 | 0.733 | 145,316 | 0.271 |
| solar | 633,568 | 898 | 898 | 1.000 | 1,408 | 0.386 | 449 | 0.781 | 7,337 | 0.133 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,728 | 1,477 | 1,477 | 1.000 | 2,190 | 0.328 | 739 | 0.811 | 33,140 | 0.552 |
| 1 | 182,400 | 1,520 | 1,520 | 1.000 | 2,251 | 0.340 | 760 | 0.795 | 33,634 | 0.539 |
| 2 | 176,736 | 1,561 | 1,561 | 1.000 | 2,304 | 0.351 | 780 | 0.786 | 32,447 | 0.507 |
| 3 | 171,072 | 1,588 | 1,588 | 1.000 | 2,336 | 0.361 | 794 | 0.782 | 30,906 | 0.480 |
| 4 | 165,504 | 1,617 | 1,617 | 1.000 | 2,373 | 0.369 | 809 | 0.781 | 29,720 | 0.450 |
| 5 | 159,840 | 1,603 | 1,603 | 1.000 | 2,379 | 0.368 | 802 | 0.771 | 28,464 | 0.411 |
| 6 | 154,080 | 1,567 | 1,567 | 1.000 | 2,358 | 0.360 | 784 | 0.759 | 27,883 | 0.382 |
| 7 | 148,512 | 1,542 | 1,542 | 1.000 | 2,362 | 0.355 | 771 | 0.744 | 27,047 | 0.374 |
| 8 | 142,752 | 1,532 | 1,532 | 1.000 | 2,357 | 0.353 | 766 | 0.725 | 26,607 | 0.353 |
| 9 | 137,184 | 1,593 | 1,593 | 1.000 | 2,434 | 0.366 | 796 | 0.699 | 26,443 | 0.335 |
| 10 | 131,040 | 1,623 | 1,623 | 1.000 | 2,479 | 0.375 | 811 | 0.681 | 25,587 | 0.310 |
| 11 | 125,472 | 1,641 | 1,641 | 1.000 | 2,497 | 0.382 | 821 | 0.668 | 24,771 | 0.312 |
| 12 | 24,384 | 1,608 | 1,608 | 1.000 | 2,415 | 0.382 | 804 | 0.692 | 4,915 | 0.395 |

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
