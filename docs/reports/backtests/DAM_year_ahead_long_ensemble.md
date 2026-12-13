# Backtest: long_ensemble, DAM, year_ahead

Run `11d898282d1e`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 2,312,640 block forecasts, of which 1,903,008 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 1,903,008 | 1,509 | 1,570 | 0.961 | 2,270 | 0.345 | 754 | 0.758 | 352,068 | 0.463 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 396,460 | 1,925 | 2,121 | 0.908 | 2,489 | 0.300 | 963 | 0.768 | 161,735 | 0.681 |
| morning | 237,876 | 1,727 | 1,749 | 0.988 | 2,559 | 0.367 | 864 | 0.761 | 37,680 | 0.300 |
| night | 634,336 | 1,835 | 1,829 | 1.003 | 2,723 | 0.340 | 917 | 0.731 | 145,316 | 0.279 |
| solar | 634,336 | 841 | 898 | 0.937 | 1,311 | 0.370 | 421 | 0.778 | 7,337 | 0.139 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,920 | 1,244 | 1,477 | 0.843 | 1,880 | 0.282 | 622 | 0.828 | 33,182 | 0.668 |
| 1 | 182,592 | 1,416 | 1,520 | 0.932 | 2,133 | 0.320 | 708 | 0.800 | 33,676 | 0.539 |
| 2 | 176,928 | 1,490 | 1,561 | 0.955 | 2,224 | 0.335 | 745 | 0.779 | 32,489 | 0.483 |
| 3 | 171,264 | 1,537 | 1,588 | 0.968 | 2,284 | 0.349 | 769 | 0.771 | 30,948 | 0.446 |
| 4 | 165,600 | 1,565 | 1,617 | 0.968 | 2,317 | 0.357 | 782 | 0.770 | 29,741 | 0.459 |
| 5 | 160,032 | 1,564 | 1,603 | 0.976 | 2,326 | 0.358 | 782 | 0.753 | 28,506 | 0.439 |
| 6 | 154,272 | 1,527 | 1,568 | 0.974 | 2,304 | 0.351 | 763 | 0.743 | 27,925 | 0.421 |
| 7 | 148,704 | 1,500 | 1,543 | 0.973 | 2,295 | 0.346 | 750 | 0.733 | 27,089 | 0.419 |
| 8 | 142,944 | 1,515 | 1,533 | 0.988 | 2,306 | 0.350 | 757 | 0.733 | 26,649 | 0.430 |
| 9 | 137,376 | 1,562 | 1,594 | 0.980 | 2,364 | 0.358 | 781 | 0.713 | 26,485 | 0.417 |
| 10 | 131,232 | 1,597 | 1,624 | 0.984 | 2,405 | 0.369 | 798 | 0.721 | 25,629 | 0.398 |
| 11 | 125,664 | 1,657 | 1,642 | 1.010 | 2,468 | 0.385 | 829 | 0.710 | 24,813 | 0.403 |
| 12 | 24,480 | 1,745 | 1,611 | 1.083 | 2,546 | 0.403 | 872 | 0.711 | 4,936 | 0.270 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 66 | 734 | 0.157 | 915 | 0.151 |
| 1 | 64 | 940 | 0.197 | 992 | 0.196 |
| 2 | 58 | 1,011 | 0.215 | 1,038 | 0.206 |
| 3 | 56 | 1,086 | 0.232 | 1,088 | 0.203 |
| 4 | 56 | 1,089 | 0.233 | 1,111 | 0.205 |
| 5 | 54 | 1,046 | 0.222 | 1,080 | 0.205 |
| 6 | 52 | 986 | 0.206 | 1,039 | 0.203 |
| 7 | 50 | 938 | 0.192 | 978 | 0.201 |
| 8 | 48 | 1,007 | 0.208 | 1,023 | 0.202 |
| 9 | 46 | 1,043 | 0.216 | 1,101 | 0.205 |
| 10 | 44 | 1,118 | 0.231 | 1,128 | 0.211 |
| 11 | 21 | 1,203 | 0.250 | 1,191 | 0.211 |
