# Backtest: lgbm_long, DAM, year_ahead

Run `b75f897db1fc`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 2,312,640 block forecasts, of which 1,903,008 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 1,903,008 | 1,512 | 1,570 | 0.964 | 2,357 | 0.350 | 756 | 0.778 | 352,068 | 0.570 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 396,460 | 1,849 | 2,121 | 0.872 | 2,535 | 0.294 | 924 | 0.818 | 161,735 | 0.782 |
| morning | 237,876 | 1,773 | 1,749 | 1.014 | 2,674 | 0.380 | 886 | 0.778 | 37,680 | 0.384 |
| night | 634,336 | 1,866 | 1,829 | 1.020 | 2,841 | 0.349 | 933 | 0.746 | 145,316 | 0.398 |
| solar | 634,336 | 851 | 898 | 0.947 | 1,380 | 0.375 | 425 | 0.786 | 7,337 | 0.228 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,920 | 1,270 | 1,477 | 0.860 | 2,016 | 0.289 | 635 | 0.840 | 33,182 | 0.703 |
| 1 | 182,592 | 1,433 | 1,520 | 0.943 | 2,262 | 0.327 | 717 | 0.820 | 33,676 | 0.639 |
| 2 | 176,928 | 1,512 | 1,561 | 0.969 | 2,334 | 0.345 | 756 | 0.812 | 32,489 | 0.614 |
| 3 | 171,264 | 1,547 | 1,588 | 0.974 | 2,378 | 0.354 | 774 | 0.793 | 30,948 | 0.585 |
| 4 | 165,600 | 1,563 | 1,617 | 0.966 | 2,401 | 0.359 | 781 | 0.781 | 29,741 | 0.563 |
| 5 | 160,032 | 1,563 | 1,603 | 0.975 | 2,404 | 0.362 | 782 | 0.765 | 28,506 | 0.547 |
| 6 | 154,272 | 1,526 | 1,568 | 0.973 | 2,376 | 0.356 | 763 | 0.762 | 27,925 | 0.535 |
| 7 | 148,704 | 1,496 | 1,543 | 0.970 | 2,364 | 0.351 | 748 | 0.751 | 27,089 | 0.517 |
| 8 | 142,944 | 1,506 | 1,533 | 0.982 | 2,374 | 0.354 | 753 | 0.745 | 26,649 | 0.517 |
| 9 | 137,376 | 1,549 | 1,594 | 0.972 | 2,428 | 0.360 | 774 | 0.744 | 26,485 | 0.529 |
| 10 | 131,232 | 1,581 | 1,624 | 0.974 | 2,465 | 0.371 | 791 | 0.749 | 25,629 | 0.541 |
| 11 | 125,664 | 1,650 | 1,642 | 1.005 | 2,535 | 0.388 | 825 | 0.742 | 24,813 | 0.529 |
| 12 | 24,480 | 1,748 | 1,611 | 1.085 | 2,618 | 0.406 | 874 | 0.747 | 4,936 | 0.318 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 66 | 798 | 0.167 | 915 | 0.166 |
| 1 | 64 | 1,008 | 0.208 | 992 | 0.198 |
| 2 | 58 | 1,087 | 0.229 | 1,038 | 0.207 |
| 3 | 56 | 1,127 | 0.240 | 1,088 | 0.206 |
| 4 | 56 | 1,119 | 0.239 | 1,111 | 0.212 |
| 5 | 54 | 1,076 | 0.229 | 1,080 | 0.212 |
| 6 | 52 | 1,036 | 0.218 | 1,039 | 0.210 |
| 7 | 50 | 987 | 0.204 | 978 | 0.207 |
| 8 | 48 | 1,041 | 0.215 | 1,023 | 0.211 |
| 9 | 46 | 1,097 | 0.229 | 1,101 | 0.215 |
| 10 | 44 | 1,163 | 0.244 | 1,128 | 0.222 |
| 11 | 21 | 1,247 | 0.265 | 1,191 | 0.221 |
