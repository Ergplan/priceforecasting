# Backtest: ridge_long, DAM, year_ahead

Run `ade98497ad98`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 2,312,640 block forecasts, of which 1,903,008 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 1,903,008 | 2,001 | 1,570 | 1.275 | 2,933 | 0.483 | 1,000 | 0.538 | 352,068 | 0.371 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 396,460 | 2,309 | 2,121 | 1.088 | 3,039 | 0.393 | 1,154 | 0.563 | 161,735 | 0.544 |
| morning | 237,876 | 2,181 | 1,749 | 1.247 | 3,126 | 0.467 | 1,091 | 0.477 | 37,680 | 0.128 |
| night | 634,336 | 2,297 | 1,829 | 1.256 | 3,234 | 0.497 | 1,149 | 0.549 | 145,316 | 0.254 |
| solar | 634,336 | 1,443 | 898 | 1.607 | 2,431 | 0.532 | 722 | 0.534 | 7,337 | 0.111 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,920 | 1,548 | 1,477 | 1.048 | 2,218 | 0.371 | 774 | 0.621 | 33,182 | 0.486 |
| 1 | 182,592 | 1,934 | 1,520 | 1.272 | 2,789 | 0.481 | 967 | 0.551 | 33,676 | 0.394 |
| 2 | 176,928 | 2,072 | 1,561 | 1.328 | 2,997 | 0.520 | 1,036 | 0.529 | 32,489 | 0.379 |
| 3 | 171,264 | 2,253 | 1,588 | 1.419 | 3,280 | 0.533 | 1,126 | 0.524 | 30,948 | 0.358 |
| 4 | 165,600 | 2,284 | 1,617 | 1.412 | 3,319 | 0.524 | 1,142 | 0.519 | 29,741 | 0.371 |
| 5 | 160,032 | 2,306 | 1,603 | 1.438 | 3,330 | 0.512 | 1,153 | 0.509 | 28,506 | 0.369 |
| 6 | 154,272 | 2,150 | 1,568 | 1.371 | 3,115 | 0.513 | 1,075 | 0.519 | 27,925 | 0.369 |
| 7 | 148,704 | 2,058 | 1,543 | 1.334 | 3,006 | 0.512 | 1,029 | 0.521 | 27,089 | 0.360 |
| 8 | 142,944 | 1,942 | 1,533 | 1.266 | 2,880 | 0.488 | 971 | 0.536 | 26,649 | 0.358 |
| 9 | 137,376 | 1,875 | 1,594 | 1.176 | 2,799 | 0.465 | 937 | 0.545 | 26,485 | 0.355 |
| 10 | 131,232 | 1,766 | 1,624 | 1.088 | 2,617 | 0.439 | 883 | 0.541 | 25,629 | 0.358 |
| 11 | 125,664 | 1,761 | 1,642 | 1.072 | 2,580 | 0.435 | 880 | 0.527 | 24,813 | 0.308 |
| 12 | 24,480 | 1,915 | 1,611 | 1.188 | 2,733 | 0.461 | 957 | 0.531 | 4,936 | 0.095 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 66 | 1,163 | 0.250 | 915 | 0.195 |
| 1 | 64 | 1,544 | 0.327 | 992 | 0.281 |
| 2 | 58 | 1,716 | 0.371 | 1,038 | nan |
| 3 | 56 | 1,830 | 0.412 | 1,088 | nan |
| 4 | 56 | 1,809 | 0.411 | 1,111 | 0.300 |
| 5 | 54 | 1,851 | 0.423 | 1,080 | 0.276 |
| 6 | 52 | 1,676 | 0.379 | 1,039 | 0.278 |
| 7 | 50 | 1,572 | 0.349 | 978 | nan |
| 8 | 48 | 1,423 | 0.298 | 1,023 | nan |
| 9 | 46 | 1,333 | 0.270 | 1,101 | nan |
| 10 | 44 | 1,178 | 0.234 | 1,128 | 0.251 |
| 11 | 21 | 1,254 | 0.251 | 1,191 | 0.223 |
