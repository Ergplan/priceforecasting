# GDAM month_ahead: models against the seasonal naive

Out-of-sample backtest figures, Rs/MWh. `rmae` below 1 beats the baseline on the same rows. `coverage_10_90` should be near 0.80.

## Overall

| model | n | mae | naive_mae | rmae | pinball_10 | pinball_50 | pinball_90 | coverage_10_90 | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| seasonal_curve | 187,872 | 1,242 | 1,468 | 0.846 | 258 | 621 | 305 | 0.736 | 0.729 |
| seasonal_naive | 187,872 | 1,468 | 1,468 | 1.000 | 334 | 734 | 380 | 0.801 | 0.598 |

## By time of day

| model | block_group | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| seasonal_curve | evening_peak | 39,140 | 1,538 | 0.838 | 0.805 |
| seasonal_naive | evening_peak | 39,140 | 1,836 | 1.000 | 0.792 |
| seasonal_curve | morning | 23,484 | 1,338 | 0.858 | 0.721 |
| seasonal_naive | morning | 23,484 | 1,560 | 1.000 | 0.822 |
| seasonal_curve | night | 62,624 | 1,544 | 0.891 | 0.733 |
| seasonal_naive | night | 62,624 | 1,733 | 1.000 | 0.774 |
| seasonal_curve | solar | 62,624 | 717 | 0.764 | 0.703 |
| seasonal_naive | solar | 62,624 | 939 | 1.000 | 0.826 |

## By season

| model | season | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| seasonal_curve | monsoon | 68,544 | 1,350 | 0.805 | 0.704 |
| seasonal_naive | monsoon | 68,544 | 1,677 | 1.000 | 0.761 |
| seasonal_curve | post_monsoon | 34,560 | 1,238 | 0.759 | 0.698 |
| seasonal_naive | post_monsoon | 34,560 | 1,630 | 1.000 | 0.798 |
| seasonal_curve | summer | 48,672 | 1,375 | 0.953 | 0.698 |
| seasonal_naive | summer | 48,672 | 1,444 | 1.000 | 0.799 |
| seasonal_curve | winter | 36,096 | 859 | 0.904 | 0.884 |
| seasonal_naive | winter | 36,096 | 951 | 1.000 | 0.884 |

## By day type

| model | day_type | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| seasonal_curve | weekday | 134,688 | 1,222 | 0.835 | 0.744 |
| seasonal_naive | weekday | 134,688 | 1,464 | 1.000 | 0.798 |
| seasonal_curve | weekend | 53,184 | 1,291 | 0.873 | 0.716 |
| seasonal_naive | weekend | 53,184 | 1,478 | 1.000 | 0.810 |

## Regimes where a model loses to the baseline

| model | season | day_type | block_group | n | mae | naive_mae | rmae |
|---|---|---|---|---|---|---|---|
| seasonal_curve | winter | weekend | night | 3,296 | 528 | 405 | 1.303 |
| seasonal_curve | summer | weekend | morning | 1,752 | 1,455 | 1,300 | 1.119 |
| seasonal_curve | summer | weekday | morning | 4,332 | 1,356 | 1,305 | 1.039 |
| seasonal_curve | summer | weekday | solar | 11,552 | 600 | 581 | 1.033 |
| seasonal_curve | winter | weekday | night | 8,736 | 503 | 500 | 1.007 |
| seasonal_curve | summer | weekday | night | 11,552 | 1,971 | 1,958 | 1.007 |

## Each model's three weakest regimes

| model | season | day_type | block_group | n | mae | rmae |
|---|---|---|---|---|---|---|
| seasonal_curve | winter | weekend | night | 3,296 | 528 | 1.303 |
| seasonal_curve | summer | weekend | morning | 1,752 | 1,455 | 1.119 |
| seasonal_curve | summer | weekday | morning | 4,332 | 1,356 | 1.039 |

Runs: seasonal_curve `707dd0ff9109`, seasonal_naive `a6fcf4813962`
