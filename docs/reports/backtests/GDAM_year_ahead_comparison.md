# GDAM year_ahead: models against the seasonal naive

Out-of-sample backtest figures, Rs/MWh. `rmae` below 1 beats the baseline on the same rows. `coverage_10_90` should be near 0.80.

## Overall

| model | n | mae | naive_mae | rmae | pinball_10 | pinball_50 | pinball_90 | coverage_10_90 | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| long_ensemble | 1,903,008 | 1,463 | 1,527 | 0.958 | 304 | 732 | 560 | 0.560 | 0.314 |
| lgbm_long | 1,903,008 | 1,492 | 1,527 | 0.977 | 416 | 746 | 622 | 0.460 | 0.341 |
| seasonal_curve | 1,903,008 | 1,508 | 1,527 | 0.987 | 284 | 754 | 531 | 0.647 | 0.451 |
| seasonal_naive | 1,903,008 | 1,527 | 1,527 | 1.000 | 359 | 764 | 514 | 0.743 | 0.441 |
| ridge_long | 1,903,008 | 1,963 | 1,527 | 1.285 | 674 | 981 | 691 | 0.519 | 0.354 |

## By time of day

| model | block_group | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| lgbm_long | evening_peak | 396,460 | 1,844 | 0.936 | 0.487 |
| long_ensemble | evening_peak | 396,460 | 1,848 | 0.938 | 0.538 |
| seasonal_curve | evening_peak | 396,460 | 1,931 | 0.980 | 0.720 |
| seasonal_naive | evening_peak | 396,460 | 1,971 | 1.000 | 0.734 |
| ridge_long | evening_peak | 396,460 | 2,215 | 1.124 | 0.511 |
| long_ensemble | morning | 237,876 | 1,615 | 0.974 | 0.578 |
| seasonal_curve | morning | 237,876 | 1,655 | 0.998 | 0.652 |
| seasonal_naive | morning | 237,876 | 1,658 | 1.000 | 0.765 |
| lgbm_long | morning | 237,876 | 1,671 | 1.008 | 0.455 |
| ridge_long | morning | 237,876 | 2,054 | 1.239 | 0.486 |
| long_ensemble | night | 634,336 | 1,822 | 0.999 | 0.548 |
| seasonal_naive | night | 634,336 | 1,823 | 1.000 | 0.737 |
| seasonal_curve | night | 634,336 | 1,840 | 1.009 | 0.639 |
| lgbm_long | night | 634,336 | 1,885 | 1.034 | 0.437 |
| ridge_long | night | 634,336 | 2,329 | 1.277 | 0.521 |
| long_ensemble | solar | 634,336 | 808 | 0.892 | 0.579 |
| lgbm_long | solar | 634,336 | 811 | 0.896 | 0.468 |
| seasonal_curve | solar | 634,336 | 857 | 0.947 | 0.607 |
| seasonal_naive | solar | 634,336 | 905 | 1.000 | 0.746 |
| ridge_long | solar | 634,336 | 1,405 | 1.552 | 0.534 |

## By season

| model | season | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| seasonal_curve | monsoon | 672,768 | 1,665 | 0.960 | 0.621 |
| long_ensemble | monsoon | 672,768 | 1,676 | 0.967 | 0.501 |
| seasonal_naive | monsoon | 672,768 | 1,734 | 1.000 | 0.707 |
| lgbm_long | monsoon | 672,768 | 1,752 | 1.011 | 0.408 |
| ridge_long | monsoon | 672,768 | 2,093 | 1.207 | 0.483 |
| seasonal_curve | post_monsoon | 371,424 | 1,613 | 0.887 | 0.624 |
| long_ensemble | post_monsoon | 371,424 | 1,645 | 0.905 | 0.505 |
| lgbm_long | post_monsoon | 371,424 | 1,738 | 0.956 | 0.370 |
| seasonal_naive | post_monsoon | 371,424 | 1,818 | 1.000 | 0.700 |
| ridge_long | post_monsoon | 371,424 | 2,374 | 1.306 | 0.498 |
| lgbm_long | summer | 445,536 | 1,405 | 0.992 | 0.467 |
| seasonal_naive | summer | 445,536 | 1,415 | 1.000 | 0.744 |
| long_ensemble | summer | 445,536 | 1,461 | 1.032 | 0.551 |
| ridge_long | summer | 445,536 | 1,573 | 1.112 | 0.542 |
| seasonal_curve | summer | 445,536 | 1,601 | 1.131 | 0.598 |
| lgbm_long | winter | 413,280 | 941 | 0.895 | 0.621 |
| long_ensemble | winter | 413,280 | 957 | 0.910 | 0.716 |
| seasonal_naive | winter | 413,280 | 1,051 | 1.000 | 0.839 |
| seasonal_curve | winter | 413,280 | 1,058 | 1.007 | 0.764 |
| ridge_long | winter | 413,280 | 1,802 | 1.715 | 0.571 |

## By day type

| model | day_type | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| long_ensemble | weekday | 1,357,824 | 1,478 | 0.961 | 0.555 |
| lgbm_long | weekday | 1,357,824 | 1,500 | 0.976 | 0.461 |
| seasonal_curve | weekday | 1,357,824 | 1,525 | 0.992 | 0.642 |
| seasonal_naive | weekday | 1,357,824 | 1,537 | 1.000 | 0.730 |
| ridge_long | weekday | 1,357,824 | 1,958 | 1.274 | 0.521 |
| long_ensemble | weekend | 545,184 | 1,427 | 0.950 | 0.572 |
| seasonal_curve | weekend | 545,184 | 1,465 | 0.975 | 0.659 |
| lgbm_long | weekend | 545,184 | 1,472 | 0.980 | 0.458 |
| seasonal_naive | weekend | 545,184 | 1,503 | 1.000 | 0.775 |
| ridge_long | weekend | 545,184 | 1,974 | 1.314 | 0.512 |

## Regimes where a model loses to the baseline

| model | season | day_type | block_group | n | mae | naive_mae | rmae |
|---|---|---|---|---|---|---|---|
| ridge_long | winter | weekend | night | 38,464 | 1,647 | 540 | 3.047 |
| ridge_long | winter | weekday | night | 99,296 | 1,583 | 606 | 2.612 |
| ridge_long | winter | weekday | solar | 99,296 | 1,621 | 881 | 1.840 |
| ridge_long | winter | weekend | solar | 38,464 | 1,741 | 1,070 | 1.627 |
| ridge_long | post_monsoon | weekday | solar | 87,712 | 2,008 | 1,264 | 1.589 |
| ridge_long | summer | weekday | solar | 105,120 | 761 | 506 | 1.503 |
| ridge_long | monsoon | weekday | solar | 160,480 | 1,334 | 894 | 1.493 |
| ridge_long | post_monsoon | weekend | solar | 36,096 | 2,024 | 1,358 | 1.491 |
| ridge_long | winter | weekday | evening_peak | 62,060 | 2,119 | 1,528 | 1.386 |
| ridge_long | monsoon | weekend | solar | 63,776 | 1,307 | 962 | 1.359 |
| ridge_long | post_monsoon | weekend | night | 36,096 | 2,675 | 1,970 | 1.358 |
| ridge_long | winter | weekend | evening_peak | 24,040 | 2,155 | 1,600 | 1.347 |
| ridge_long | summer | weekend | solar | 43,392 | 840 | 639 | 1.314 |
| ridge_long | post_monsoon | weekday | night | 87,712 | 2,552 | 1,947 | 1.311 |
| seasonal_curve | summer | weekday | solar | 105,120 | 662 | 506 | 1.308 |
| ridge_long | post_monsoon | weekend | morning | 13,536 | 2,500 | 1,942 | 1.287 |
| ridge_long | monsoon | weekend | morning | 23,916 | 1,908 | 1,488 | 1.282 |
| ridge_long | post_monsoon | weekday | morning | 32,892 | 2,479 | 1,962 | 1.263 |
| ridge_long | monsoon | weekday | morning | 60,180 | 2,115 | 1,681 | 1.258 |
| ridge_long | winter | weekday | morning | 37,236 | 2,167 | 1,737 | 1.248 |
| ridge_long | winter | weekend | morning | 14,424 | 2,259 | 1,868 | 1.209 |
| ridge_long | summer | weekend | morning | 16,272 | 1,584 | 1,318 | 1.202 |
| ridge_long | monsoon | weekend | night | 63,776 | 2,687 | 2,241 | 1.199 |
| ridge_long | monsoon | weekend | evening_peak | 39,860 | 2,221 | 1,867 | 1.189 |
| seasonal_curve | summer | weekday | morning | 39,420 | 1,609 | 1,364 | 1.180 |
| seasonal_curve | summer | weekday | night | 105,120 | 2,274 | 1,947 | 1.168 |
| ridge_long | summer | weekend | evening_peak | 27,120 | 2,085 | 1,792 | 1.163 |
| seasonal_curve | summer | weekend | morning | 16,272 | 1,526 | 1,318 | 1.158 |
| ridge_long | monsoon | weekday | night | 160,480 | 2,882 | 2,521 | 1.143 |
| ridge_long | summer | weekday | morning | 39,420 | 1,551 | 1,364 | 1.137 |
| seasonal_curve | winter | weekday | evening_peak | 62,060 | 1,729 | 1,528 | 1.131 |
| ridge_long | summer | weekend | night | 43,392 | 2,125 | 1,882 | 1.129 |
| ridge_long | post_monsoon | weekend | evening_peak | 22,560 | 2,589 | 2,296 | 1.128 |
| lgbm_long | monsoon | weekend | night | 63,776 | 2,509 | 2,241 | 1.119 |
| long_ensemble | summer | weekday | solar | 105,120 | 567 | 506 | 1.119 |
| seasonal_curve | summer | weekend | solar | 43,392 | 692 | 639 | 1.084 |
| seasonal_curve | summer | weekday | evening_peak | 65,700 | 2,289 | 2,123 | 1.078 |
| long_ensemble | summer | weekday | morning | 39,420 | 1,468 | 1,364 | 1.076 |
| seasonal_curve | winter | weekday | night | 99,296 | 647 | 606 | 1.069 |
| lgbm_long | monsoon | weekday | night | 160,480 | 2,685 | 2,521 | 1.065 |
| long_ensemble | monsoon | weekend | night | 63,776 | 2,387 | 2,241 | 1.065 |
| seasonal_curve | winter | weekday | morning | 37,236 | 1,849 | 1,737 | 1.065 |
| ridge_long | monsoon | weekday | evening_peak | 100,300 | 2,144 | 2,023 | 1.060 |
| long_ensemble | summer | weekday | night | 105,120 | 2,062 | 1,947 | 1.059 |
| ridge_long | post_monsoon | weekday | evening_peak | 54,820 | 2,522 | 2,386 | 1.057 |
| seasonal_curve | summer | weekend | night | 43,392 | 1,987 | 1,882 | 1.056 |
| seasonal_curve | monsoon | weekend | night | 63,776 | 2,357 | 2,241 | 1.052 |
| lgbm_long | summer | weekday | morning | 39,420 | 1,429 | 1,364 | 1.048 |
| long_ensemble | summer | weekend | morning | 16,272 | 1,362 | 1,318 | 1.033 |
| lgbm_long | monsoon | weekday | morning | 60,180 | 1,734 | 1,681 | 1.032 |
| seasonal_curve | winter | weekend | evening_peak | 24,040 | 1,649 | 1,600 | 1.030 |
| ridge_long | summer | weekday | night | 105,120 | 2,004 | 1,947 | 1.029 |
| seasonal_curve | summer | weekend | evening_peak | 27,120 | 1,842 | 1,792 | 1.027 |
| lgbm_long | monsoon | weekend | morning | 23,916 | 1,527 | 1,488 | 1.027 |
| lgbm_long | summer | weekday | solar | 105,120 | 519 | 506 | 1.026 |
| lgbm_long | post_monsoon | weekend | night | 36,096 | 2,011 | 1,970 | 1.021 |
| lgbm_long | summer | weekend | night | 43,392 | 1,916 | 1,882 | 1.018 |
| long_ensemble | summer | weekend | night | 43,392 | 1,909 | 1,882 | 1.015 |
| lgbm_long | summer | weekend | morning | 16,272 | 1,335 | 1,318 | 1.013 |
| long_ensemble | winter | weekday | evening_peak | 62,060 | 1,546 | 1,528 | 1.011 |
| seasonal_curve | monsoon | weekend | evening_peak | 39,860 | 1,882 | 1,867 | 1.008 |
| lgbm_long | summer | weekday | night | 105,120 | 1,955 | 1,947 | 1.004 |
| lgbm_long | monsoon | weekend | evening_peak | 39,860 | 1,873 | 1,867 | 1.003 |
| long_ensemble | monsoon | weekday | night | 160,480 | 2,521 | 2,521 | 1.000 |

## Each model's three weakest regimes

| model | season | day_type | block_group | n | mae | rmae |
|---|---|---|---|---|---|---|
| lgbm_long | monsoon | weekend | night | 63,776 | 2,509 | 1.119 |
| lgbm_long | monsoon | weekday | night | 160,480 | 2,685 | 1.065 |
| lgbm_long | summer | weekday | morning | 39,420 | 1,429 | 1.048 |
| long_ensemble | summer | weekday | solar | 105,120 | 567 | 1.119 |
| long_ensemble | summer | weekday | morning | 39,420 | 1,468 | 1.076 |
| long_ensemble | monsoon | weekend | night | 63,776 | 2,387 | 1.065 |
| ridge_long | winter | weekend | night | 38,464 | 1,647 | 3.047 |
| ridge_long | winter | weekday | night | 99,296 | 1,583 | 2.612 |
| ridge_long | winter | weekday | solar | 99,296 | 1,621 | 1.840 |
| seasonal_curve | summer | weekday | solar | 105,120 | 662 | 1.308 |
| seasonal_curve | summer | weekday | morning | 39,420 | 1,609 | 1.180 |
| seasonal_curve | summer | weekday | night | 105,120 | 2,274 | 1.168 |

Runs: lgbm_long `538f9620e459`, long_ensemble `9cf3cb9f5b59`, ridge_long `7675096feab5`, seasonal_curve `98238f24bec2`, seasonal_naive `3bcf81e00a92`
