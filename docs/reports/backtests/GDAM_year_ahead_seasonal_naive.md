# Backtest: seasonal_naive, GDAM, year_ahead

Run `a57138f68be5`. Issues 2024-03-16 to 2026-12-01 (66 issues, 66 refits). 2,312,640 block forecasts, of which 1,900,704 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 1,900,704 | 1,528 | 1,528 | 1.000 | 2,234 | 0.313 | 764 | 0.743 | 356,227 | 0.441 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 395,980 | 1,972 | 1,972 | 1.000 | 2,460 | 0.289 | 986 | 0.734 | 161,945 | 0.650 |
| morning | 237,588 | 1,655 | 1,655 | 1.000 | 2,391 | 0.320 | 828 | 0.766 | 34,406 | 0.266 |
| night | 633,568 | 1,825 | 1,825 | 1.000 | 2,668 | 0.304 | 912 | 0.737 | 156,169 | 0.273 |
| solar | 633,568 | 906 | 906 | 1.000 | 1,390 | 0.336 | 453 | 0.746 | 3,707 | 0.039 |

## By lead month

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 181,728 | 1,467 | 1,467 | 1.000 | 2,100 | 0.298 | 733 | 0.801 | 33,532 | 0.600 |
| 1 | 182,400 | 1,502 | 1,502 | 1.000 | 2,160 | 0.305 | 751 | 0.788 | 34,178 | 0.569 |
| 2 | 176,736 | 1,537 | 1,537 | 1.000 | 2,206 | 0.313 | 768 | 0.771 | 32,734 | 0.530 |
| 3 | 171,072 | 1,573 | 1,573 | 1.000 | 2,242 | 0.323 | 787 | 0.772 | 31,239 | 0.507 |
| 4 | 165,504 | 1,590 | 1,590 | 1.000 | 2,264 | 0.327 | 795 | 0.771 | 30,019 | 0.470 |
| 5 | 159,840 | 1,571 | 1,571 | 1.000 | 2,262 | 0.324 | 785 | 0.767 | 28,733 | 0.430 |
| 6 | 154,080 | 1,523 | 1,523 | 1.000 | 2,233 | 0.314 | 762 | 0.752 | 28,125 | 0.410 |
| 7 | 148,512 | 1,483 | 1,483 | 1.000 | 2,221 | 0.306 | 741 | 0.733 | 27,249 | 0.372 |
| 8 | 142,752 | 1,465 | 1,465 | 1.000 | 2,211 | 0.301 | 732 | 0.709 | 26,827 | 0.345 |
| 9 | 137,184 | 1,514 | 1,514 | 1.000 | 2,283 | 0.310 | 757 | 0.682 | 26,880 | 0.322 |
| 10 | 131,040 | 1,549 | 1,549 | 1.000 | 2,335 | 0.318 | 775 | 0.663 | 26,278 | 0.311 |
| 11 | 125,472 | 1,570 | 1,570 | 1.000 | 2,356 | 0.324 | 785 | 0.647 | 25,390 | 0.316 |
| 12 | 24,384 | 1,522 | 1,522 | 1.000 | 2,258 | 0.318 | 761 | 0.687 | 5,043 | 0.415 |

## Monthly level and daily shape, by lead month

Delivery months at least 90% covered by the issue. `level_mae` is the error on the monthly average price; `shape_mae` is the error on each block's ratio to the monthly average.

| lead_month | months | level_mae | level_mape | naive_level_mae | shape_mae |
|---|---|---|---|---|---|
| 0 | 66 | 926 | 0.180 | 926 | 0.159 |
| 1 | 64 | 1,011 | 0.196 | 1,011 | 0.180 |
| 2 | 58 | 1,076 | 0.210 | 1,076 | 0.181 |
| 3 | 56 | 1,123 | 0.219 | 1,123 | 0.178 |
| 4 | 56 | 1,147 | 0.224 | 1,147 | 0.177 |
| 5 | 54 | 1,114 | 0.215 | 1,114 | 0.180 |
| 6 | 52 | 1,059 | 0.202 | 1,059 | 0.177 |
| 7 | 50 | 994 | 0.186 | 994 | 0.174 |
| 8 | 48 | 1,034 | 0.192 | 1,034 | 0.169 |
| 9 | 46 | 1,098 | 0.203 | 1,098 | 0.170 |
| 10 | 44 | 1,133 | 0.209 | 1,133 | 0.171 |
| 11 | 21 | 1,184 | 0.218 | 1,184 | 0.168 |
