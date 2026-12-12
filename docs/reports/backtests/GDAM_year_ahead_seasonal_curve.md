# Backtest: seasonal_curve, GDAM, year_ahead

Run `d70d56629e7d`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 2,312,640 block forecasts, of which 1,900,704 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 1,900,704 | 1,508 | 1,528 | 0.987 | 2,167 | 0.311 | 754 | 0.647 | 356,227 | 0.451 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 395,980 | 1,931 | 1,972 | 0.979 | 2,427 | 0.280 | 965 | 0.720 | 161,945 | 0.687 |
| morning | 237,588 | 1,653 | 1,655 | 0.998 | 2,312 | 0.322 | 826 | 0.653 | 34,406 | 0.249 |
| night | 633,568 | 1,841 | 1,825 | 1.009 | 2,616 | 0.306 | 920 | 0.639 | 156,169 | 0.262 |
| solar | 633,568 | 858 | 906 | 0.947 | 1,248 | 0.331 | 429 | 0.607 | 3,707 | 0.034 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,728 | 1,252 | 1,467 | 0.854 | 1,755 | 0.262 | 626 | 0.737 | 33,532 | 0.722 |
| 1 | 182,400 | 1,408 | 1,502 | 0.938 | 1,986 | 0.291 | 704 | 0.717 | 34,178 | 0.618 |
| 2 | 176,736 | 1,490 | 1,537 | 0.969 | 2,111 | 0.305 | 745 | 0.679 | 32,734 | 0.535 |
| 3 | 171,072 | 1,555 | 1,573 | 0.989 | 2,191 | 0.320 | 778 | 0.668 | 31,239 | 0.493 |
| 4 | 165,504 | 1,584 | 1,590 | 0.996 | 2,227 | 0.328 | 792 | 0.655 | 30,019 | 0.445 |
| 5 | 159,840 | 1,587 | 1,571 | 1.010 | 2,247 | 0.329 | 793 | 0.623 | 28,733 | 0.408 |
| 6 | 154,080 | 1,552 | 1,523 | 1.019 | 2,229 | 0.321 | 776 | 0.629 | 28,125 | 0.366 |
| 7 | 148,512 | 1,516 | 1,483 | 1.022 | 2,229 | 0.312 | 758 | 0.622 | 27,249 | 0.352 |
| 8 | 142,752 | 1,484 | 1,465 | 1.014 | 2,197 | 0.304 | 742 | 0.607 | 26,827 | 0.369 |
| 9 | 137,184 | 1,510 | 1,514 | 0.997 | 2,231 | 0.307 | 755 | 0.604 | 26,880 | 0.330 |
| 10 | 131,040 | 1,584 | 1,549 | 1.022 | 2,303 | 0.324 | 792 | 0.585 | 26,278 | 0.312 |
| 11 | 125,472 | 1,631 | 1,570 | 1.039 | 2,357 | 0.336 | 816 | 0.580 | 25,390 | 0.357 |
| 12 | 24,384 | 1,719 | 1,522 | 1.129 | 2,418 | 0.356 | 860 | 0.585 | 5,043 | 0.313 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 66 | 696 | 0.143 | 926 | 0.138 |
| 1 | 64 | 889 | 0.178 | 1,011 | 0.181 |
| 2 | 58 | 1,067 | 0.215 | 1,076 | 0.191 |
| 3 | 56 | 1,120 | 0.225 | 1,123 | 0.186 |
| 4 | 56 | 1,163 | 0.232 | 1,147 | 0.182 |
| 5 | 54 | 1,137 | 0.225 | 1,114 | 0.186 |
| 6 | 52 | 1,088 | 0.212 | 1,059 | 0.184 |
| 7 | 50 | 1,005 | 0.191 | 994 | 0.182 |
| 8 | 48 | 974 | 0.185 | 1,034 | 0.180 |
| 9 | 46 | 1,012 | 0.192 | 1,098 | 0.180 |
| 10 | 44 | 1,106 | 0.209 | 1,133 | 0.184 |
| 11 | 21 | 1,140 | 0.212 | 1,184 | 0.189 |
