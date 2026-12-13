# Backtest: ridge_long, GDAM, year_ahead

Run `844f5e44d314`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 2,312,640 block forecasts, of which 1,903,008 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 1,903,008 | 1,963 | 1,527 | 1.285 | 2,836 | 0.432 | 981 | 0.737 | 356,563 | 0.601 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 396,460 | 2,215 | 1,971 | 1.124 | 2,893 | 0.354 | 1,108 | 0.789 | 162,089 | 0.821 |
| morning | 237,876 | 2,054 | 1,658 | 1.239 | 2,898 | 0.412 | 1,027 | 0.738 | 34,598 | 0.468 |
| night | 634,336 | 2,329 | 1,823 | 1.277 | 3,197 | 0.424 | 1,165 | 0.681 | 156,169 | 0.415 |
| solar | 634,336 | 1,405 | 905 | 1.552 | 2,350 | 0.495 | 702 | 0.761 | 3,707 | 0.096 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,920 | 1,510 | 1,466 | 1.030 | 2,129 | 0.344 | 755 | 0.818 | 33,560 | 0.805 |
| 1 | 182,592 | 1,983 | 1,501 | 1.321 | 2,806 | 0.480 | 991 | 0.769 | 34,206 | 0.712 |
| 2 | 176,928 | 2,090 | 1,536 | 1.361 | 2,980 | 0.508 | 1,045 | 0.761 | 32,762 | 0.648 |
| 3 | 171,264 | 2,196 | 1,572 | 1.397 | 3,133 | 0.508 | 1,098 | 0.721 | 31,267 | 0.587 |
| 4 | 165,600 | 2,207 | 1,589 | 1.389 | 3,157 | 0.476 | 1,103 | 0.689 | 30,033 | 0.541 |
| 5 | 160,032 | 2,266 | 1,570 | 1.443 | 3,218 | 0.447 | 1,133 | 0.692 | 28,761 | 0.521 |
| 6 | 154,272 | 2,171 | 1,523 | 1.425 | 3,131 | 0.428 | 1,085 | 0.708 | 28,153 | 0.530 |
| 7 | 148,704 | 2,049 | 1,483 | 1.382 | 2,969 | 0.427 | 1,024 | 0.694 | 27,277 | 0.516 |
| 8 | 142,944 | 1,879 | 1,464 | 1.283 | 2,741 | 0.405 | 940 | 0.710 | 26,855 | 0.527 |
| 9 | 137,376 | 1,756 | 1,514 | 1.160 | 2,562 | 0.374 | 878 | 0.720 | 26,908 | 0.519 |
| 10 | 131,232 | 1,662 | 1,549 | 1.073 | 2,433 | 0.362 | 831 | 0.742 | 26,306 | 0.565 |
| 11 | 125,664 | 1,686 | 1,569 | 1.074 | 2,436 | 0.379 | 843 | 0.807 | 25,418 | 0.688 |
| 12 | 24,480 | 1,853 | 1,522 | 1.217 | 2,575 | 0.403 | 926 | 0.793 | 5,057 | 0.567 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 66 | 1,215 | 0.241 | 926 | 0.205 |
| 1 | 64 | 1,568 | 0.308 | 1,011 | 0.264 |
| 2 | 58 | 1,746 | 0.349 | 1,076 | nan |
| 3 | 56 | 1,800 | 0.369 | 1,123 | nan |
| 4 | 56 | 1,852 | 0.385 | 1,147 | 0.278 |
| 5 | 54 | 1,889 | 0.392 | 1,114 | 0.229 |
| 6 | 52 | 1,603 | 0.323 | 1,059 | 0.227 |
| 7 | 50 | 1,487 | 0.295 | 994 | 0.235 |
| 8 | 48 | 1,390 | 0.269 | 1,034 | 0.226 |
| 9 | 46 | 1,205 | 0.227 | 1,098 | 0.201 |
| 10 | 44 | 1,163 | 0.218 | 1,133 | 0.186 |
| 11 | 21 | 1,186 | 0.221 | 1,184 | 0.176 |
