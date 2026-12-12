# DAM month_ahead: models against the seasonal naive

Out-of-sample backtest figures, Rs/MWh. `rmae` below 1 beats the baseline on the same rows. `coverage_10_90` should be near 0.80.

## Overall

| model | n | mae | naive_mae | rmae | pinball_10 | pinball_50 | pinball_90 | coverage_10_90 | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| seasonal_curve | 187,872 | 1,313 | 1,480 | 0.887 | 265 | 656 | 334 | 0.723 | 0.697 |
| seasonal_naive | 187,872 | 1,480 | 1,480 | 1.000 | 335 | 740 | 419 | 0.811 | 0.552 |

## By time of day

| model | block_group | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| seasonal_curve | evening_peak | 39,140 | 1,722 | 0.876 | 0.776 |
| seasonal_naive | evening_peak | 39,140 | 1,966 | 1.000 | 0.804 |
| seasonal_curve | morning | 23,484 | 1,423 | 0.883 | 0.707 |
| seasonal_naive | morning | 23,484 | 1,611 | 1.000 | 0.819 |
| seasonal_curve | night | 62,624 | 1,601 | 0.923 | 0.730 |
| seasonal_naive | night | 62,624 | 1,735 | 1.000 | 0.771 |
| seasonal_curve | solar | 62,624 | 728 | 0.833 | 0.690 |
| seasonal_naive | solar | 62,624 | 873 | 1.000 | 0.852 |

## By season

| model | season | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| seasonal_curve | monsoon | 68,544 | 1,416 | 0.824 | 0.696 |
| seasonal_naive | monsoon | 68,544 | 1,717 | 1.000 | 0.779 |
| seasonal_curve | post_monsoon | 34,560 | 1,351 | 0.830 | 0.672 |
| seasonal_naive | post_monsoon | 34,560 | 1,627 | 1.000 | 0.807 |
| seasonal_naive | summer | 48,672 | 1,430 | 1.000 | 0.805 |
| seasonal_curve | summer | 48,672 | 1,459 | 1.020 | 0.674 |
| seasonal_curve | winter | 36,096 | 885 | 0.923 | 0.890 |
| seasonal_naive | winter | 36,096 | 958 | 1.000 | 0.884 |

## By day type

| model | day_type | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| seasonal_curve | weekday | 134,688 | 1,282 | 0.870 | 0.737 |
| seasonal_naive | weekday | 134,688 | 1,474 | 1.000 | 0.808 |
| seasonal_curve | weekend | 53,184 | 1,390 | 0.930 | 0.689 |
| seasonal_naive | weekend | 53,184 | 1,495 | 1.000 | 0.818 |

## Regimes where a model loses to the baseline

| model | season | day_type | block_group | n | mae | naive_mae | rmae |
|---|---|---|---|---|---|---|---|
| seasonal_curve | summer | weekend | morning | 1,752 | 1,442 | 1,008 | 1.431 |
| seasonal_curve | winter | weekend | night | 3,296 | 488 | 352 | 1.385 |
| seasonal_curve | summer | weekday | morning | 4,332 | 1,392 | 1,108 | 1.256 |
| seasonal_curve | summer | weekday | solar | 11,552 | 575 | 517 | 1.112 |
| seasonal_curve | winter | weekday | night | 8,736 | 446 | 413 | 1.079 |
| seasonal_curve | summer | weekend | night | 4,672 | 1,952 | 1,873 | 1.042 |
| seasonal_curve | summer | weekday | night | 11,552 | 2,073 | 2,011 | 1.031 |
| seasonal_curve | summer | weekend | solar | 4,672 | 715 | 709 | 1.009 |

## Each model's three weakest regimes

| model | season | day_type | block_group | n | mae | rmae |
|---|---|---|---|---|---|---|
| seasonal_curve | summer | weekend | morning | 1,752 | 1,442 | 1.431 |
| seasonal_curve | winter | weekend | night | 3,296 | 488 | 1.385 |
| seasonal_curve | summer | weekday | morning | 4,332 | 1,392 | 1.256 |

Runs: seasonal_curve `c53329284b2b`, seasonal_naive `6bb799fcda31`
