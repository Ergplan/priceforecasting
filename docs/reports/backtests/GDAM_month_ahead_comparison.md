# GDAM month_ahead: models against the seasonal naive

Out-of-sample backtest figures, Rs/MWh. `rmae` below 1 beats the baseline on the same rows. `coverage_10_90` should be near 0.80.

## Overall

| model | n | mae | naive_mae | rmae | pinball_10 | pinball_50 | pinball_90 | coverage_10_90 | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| long_ensemble | 188,064 | 1,185 | 1,468 | 0.807 | 281 | 592 | 296 | 0.834 | 0.723 |
| lgbm_long | 188,064 | 1,190 | 1,468 | 0.811 | 324 | 595 | 315 | 0.838 | 0.739 |
| seasonal_curve | 188,064 | 1,242 | 1,468 | 0.846 | 271 | 621 | 296 | 0.802 | 0.767 |
| ridge_long | 170,784 | 1,412 | 1,480 | 0.954 | 447 | 706 | 385 | 0.852 | 0.820 |
| seasonal_naive | 188,064 | 1,468 | 1,468 | 1.000 | 334 | 734 | 379 | 0.801 | 0.598 |

## By time of day

| model | block_group | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| long_ensemble | evening_peak | 39,180 | 1,493 | 0.814 | 0.831 |
| lgbm_long | evening_peak | 39,180 | 1,512 | 0.824 | 0.843 |
| seasonal_curve | evening_peak | 39,180 | 1,538 | 0.838 | 0.841 |
| ridge_long | evening_peak | 35,580 | 1,657 | 0.897 | 0.877 |
| seasonal_naive | evening_peak | 39,180 | 1,835 | 1.000 | 0.792 |
| long_ensemble | morning | 23,508 | 1,266 | 0.811 | 0.844 |
| lgbm_long | morning | 23,508 | 1,285 | 0.823 | 0.846 |
| seasonal_curve | morning | 23,508 | 1,339 | 0.858 | 0.790 |
| ridge_long | morning | 21,348 | 1,472 | 0.900 | 0.859 |
| seasonal_naive | morning | 23,508 | 1,561 | 1.000 | 0.822 |
| long_ensemble | night | 62,688 | 1,484 | 0.857 | 0.794 |
| lgbm_long | night | 62,688 | 1,485 | 0.858 | 0.794 |
| seasonal_curve | night | 62,688 | 1,544 | 0.892 | 0.799 |
| ridge_long | night | 56,928 | 1,675 | 0.969 | 0.822 |
| seasonal_naive | night | 62,688 | 1,732 | 1.000 | 0.774 |
| lgbm_long | solar | 62,688 | 659 | 0.702 | 0.875 |
| long_ensemble | solar | 62,688 | 662 | 0.705 | 0.871 |
| seasonal_curve | solar | 62,688 | 717 | 0.764 | 0.786 |
| seasonal_naive | solar | 62,688 | 939 | 1.000 | 0.826 |
| ridge_long | solar | 56,928 | 975 | 1.032 | 0.863 |

## By season

| model | season | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| long_ensemble | monsoon | 68,544 | 1,341 | 0.800 | 0.796 |
| seasonal_curve | monsoon | 68,544 | 1,350 | 0.805 | 0.784 |
| lgbm_long | monsoon | 68,544 | 1,387 | 0.827 | 0.800 |
| ridge_long | monsoon | 64,224 | 1,719 | 0.999 | 0.778 |
| seasonal_naive | monsoon | 68,544 | 1,677 | 1.000 | 0.761 |
| lgbm_long | post_monsoon | 34,560 | 1,115 | 0.684 | 0.896 |
| long_ensemble | post_monsoon | 34,560 | 1,145 | 0.702 | 0.885 |
| seasonal_curve | post_monsoon | 34,560 | 1,238 | 0.759 | 0.801 |
| ridge_long | post_monsoon | 34,560 | 1,467 | 0.900 | 0.904 |
| seasonal_naive | post_monsoon | 34,560 | 1,630 | 1.000 | 0.798 |
| lgbm_long | summer | 48,672 | 1,266 | 0.877 | 0.799 |
| long_ensemble | summer | 48,672 | 1,285 | 0.890 | 0.787 |
| ridge_long | summer | 35,712 | 1,338 | 0.928 | 0.823 |
| seasonal_curve | summer | 48,672 | 1,375 | 0.953 | 0.738 |
| seasonal_naive | summer | 48,672 | 1,444 | 1.000 | 0.799 |
| lgbm_long | winter | 36,288 | 787 | 0.829 | 0.907 |
| long_ensemble | winter | 36,288 | 792 | 0.834 | 0.919 |
| seasonal_curve | winter | 36,288 | 861 | 0.906 | 0.925 |
| ridge_long | winter | 36,288 | 892 | 0.938 | 0.962 |
| seasonal_naive | winter | 36,288 | 950 | 1.000 | 0.884 |

## By day type

| model | day_type | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| long_ensemble | weekday | 134,688 | 1,178 | 0.804 | 0.832 |
| lgbm_long | weekday | 134,688 | 1,189 | 0.812 | 0.835 |
| seasonal_curve | weekday | 134,688 | 1,222 | 0.835 | 0.806 |
| ridge_long | weekday | 122,304 | 1,402 | 0.948 | 0.854 |
| seasonal_naive | weekday | 134,688 | 1,464 | 1.000 | 0.798 |
| lgbm_long | weekend | 53,376 | 1,194 | 0.809 | 0.846 |
| long_ensemble | weekend | 53,376 | 1,202 | 0.815 | 0.839 |
| seasonal_curve | weekend | 53,376 | 1,290 | 0.874 | 0.793 |
| ridge_long | weekend | 48,480 | 1,439 | 0.969 | 0.847 |
| seasonal_naive | weekend | 53,376 | 1,476 | 1.000 | 0.810 |

## Regimes where a model loses to the baseline

| model | season | day_type | block_group | n | mae | naive_mae | rmae |
|---|---|---|---|---|---|---|---|
| seasonal_curve | winter | weekend | night | 3,360 | 541 | 403 | 1.343 |
| ridge_long | summer | weekday | solar | 8,416 | 629 | 469 | 1.341 |
| ridge_long | winter | weekend | night | 3,360 | 536 | 403 | 1.330 |
| ridge_long | summer | weekend | solar | 3,488 | 733 | 584 | 1.255 |
| seasonal_curve | summer | weekend | morning | 1,752 | 1,455 | 1,300 | 1.119 |
| ridge_long | monsoon | weekend | evening_peak | 3,780 | 1,987 | 1,791 | 1.109 |
| ridge_long | winter | weekday | night | 8,736 | 552 | 500 | 1.105 |
| ridge_long | post_monsoon | weekday | solar | 8,256 | 1,399 | 1,280 | 1.093 |
| ridge_long | monsoon | weekday | solar | 15,360 | 1,093 | 1,023 | 1.069 |
| ridge_long | monsoon | weekend | night | 6,048 | 2,355 | 2,214 | 1.064 |
| seasonal_curve | summer | weekday | morning | 4,332 | 1,356 | 1,305 | 1.039 |
| seasonal_curve | summer | weekday | solar | 11,552 | 600 | 581 | 1.033 |
| ridge_long | summer | weekend | night | 3,488 | 1,964 | 1,915 | 1.026 |
| ridge_long | monsoon | weekend | morning | 2,268 | 1,613 | 1,597 | 1.010 |
| seasonal_curve | winter | weekday | night | 8,736 | 503 | 500 | 1.007 |
| seasonal_curve | summer | weekday | night | 11,552 | 1,971 | 1,958 | 1.007 |

## Each model's three weakest regimes

| model | season | day_type | block_group | n | mae | rmae |
|---|---|---|---|---|---|---|
| lgbm_long | summer | weekend | night | 4,672 | 1,833 | 0.978 |
| lgbm_long | summer | weekday | night | 11,552 | 1,872 | 0.956 |
| lgbm_long | monsoon | weekend | night | 6,496 | 2,039 | 0.951 |
| long_ensemble | summer | weekend | night | 4,672 | 1,819 | 0.970 |
| long_ensemble | summer | weekday | night | 11,552 | 1,899 | 0.970 |
| long_ensemble | winter | weekend | night | 3,360 | 386 | 0.959 |
| ridge_long | summer | weekday | solar | 8,416 | 629 | 1.341 |
| ridge_long | winter | weekend | night | 3,360 | 536 | 1.330 |
| ridge_long | summer | weekend | solar | 3,488 | 733 | 1.255 |
| seasonal_curve | winter | weekend | night | 3,360 | 541 | 1.343 |
| seasonal_curve | summer | weekend | morning | 1,752 | 1,455 | 1.119 |
| seasonal_curve | summer | weekday | morning | 4,332 | 1,356 | 1.039 |

Runs: lgbm_long `25bb2453b913`, long_ensemble `9026ce8e6f71`, ridge_long `90492815b52b`, seasonal_curve `2ccff73c281d`, seasonal_naive `6bafb32b2773`
