# DAM month_ahead: models against the seasonal naive

Out-of-sample backtest figures, Rs/MWh. `rmae` below 1 beats the baseline on the same rows. `coverage_10_90` should be near 0.80.

## Overall

| model | n | mae | naive_mae | rmae | pinball_10 | pinball_50 | pinball_90 | coverage_10_90 | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| lgbm_long | 188,064 | 1,219 | 1,480 | 0.823 | 334 | 609 | 338 | 0.836 | 0.736 |
| long_ensemble | 188,064 | 1,232 | 1,480 | 0.832 | 285 | 616 | 322 | 0.827 | 0.703 |
| seasonal_curve | 188,064 | 1,313 | 1,480 | 0.887 | 273 | 656 | 324 | 0.792 | 0.740 |
| seasonal_naive | 188,064 | 1,480 | 1,480 | 1.000 | 335 | 740 | 419 | 0.811 | 0.552 |
| ridge_long | 170,784 | 1,513 | 1,505 | 1.006 | 427 | 757 | 422 | 0.856 | 0.788 |

## By time of day

| model | block_group | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| lgbm_long | evening_peak | 39,180 | 1,534 | 0.781 | 0.844 |
| long_ensemble | evening_peak | 39,180 | 1,591 | 0.810 | 0.831 |
| seasonal_curve | evening_peak | 39,180 | 1,721 | 0.876 | 0.840 |
| ridge_long | evening_peak | 35,580 | 1,841 | 0.926 | 0.881 |
| seasonal_naive | evening_peak | 39,180 | 1,965 | 1.000 | 0.804 |
| long_ensemble | morning | 23,508 | 1,331 | 0.825 | 0.845 |
| lgbm_long | morning | 23,508 | 1,342 | 0.832 | 0.845 |
| seasonal_curve | morning | 23,508 | 1,425 | 0.884 | 0.777 |
| ridge_long | morning | 21,348 | 1,586 | 0.935 | 0.855 |
| seasonal_naive | morning | 23,508 | 1,613 | 1.000 | 0.818 |
| lgbm_long | night | 62,688 | 1,517 | 0.875 | 0.802 |
| long_ensemble | night | 62,688 | 1,530 | 0.882 | 0.798 |
| seasonal_curve | night | 62,688 | 1,600 | 0.923 | 0.795 |
| seasonal_naive | night | 62,688 | 1,734 | 1.000 | 0.771 |
| ridge_long | night | 56,928 | 1,779 | 1.029 | 0.831 |
| long_ensemble | solar | 62,688 | 672 | 0.770 | 0.845 |
| lgbm_long | solar | 62,688 | 677 | 0.775 | 0.863 |
| seasonal_curve | solar | 62,688 | 728 | 0.833 | 0.765 |
| seasonal_naive | solar | 62,688 | 873 | 1.000 | 0.852 |
| ridge_long | solar | 56,928 | 1,015 | 1.120 | 0.866 |

## By season

| model | season | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| long_ensemble | monsoon | 68,544 | 1,383 | 0.806 | 0.797 |
| lgbm_long | monsoon | 68,544 | 1,409 | 0.820 | 0.808 |
| seasonal_curve | monsoon | 68,544 | 1,416 | 0.824 | 0.778 |
| seasonal_naive | monsoon | 68,544 | 1,717 | 1.000 | 0.779 |
| ridge_long | monsoon | 64,224 | 1,796 | 1.019 | 0.795 |
| lgbm_long | post_monsoon | 34,560 | 1,219 | 0.749 | 0.874 |
| long_ensemble | post_monsoon | 34,560 | 1,251 | 0.769 | 0.857 |
| seasonal_curve | post_monsoon | 34,560 | 1,351 | 0.830 | 0.801 |
| seasonal_naive | post_monsoon | 34,560 | 1,627 | 1.000 | 0.807 |
| ridge_long | post_monsoon | 34,560 | 1,673 | 1.028 | 0.893 |
| lgbm_long | summer | 48,672 | 1,301 | 0.910 | 0.798 |
| long_ensemble | summer | 48,672 | 1,338 | 0.936 | 0.774 |
| ridge_long | summer | 35,712 | 1,454 | 0.985 | 0.834 |
| seasonal_naive | summer | 48,672 | 1,430 | 1.000 | 0.805 |
| seasonal_curve | summer | 48,672 | 1,459 | 1.020 | 0.706 |
| lgbm_long | winter | 36,288 | 748 | 0.780 | 0.906 |
| long_ensemble | winter | 36,288 | 785 | 0.818 | 0.925 |
| seasonal_curve | winter | 36,288 | 885 | 0.923 | 0.926 |
| ridge_long | winter | 36,288 | 920 | 0.958 | 0.952 |
| seasonal_naive | winter | 36,288 | 959 | 1.000 | 0.884 |

## By day type

| model | day_type | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| lgbm_long | weekday | 134,688 | 1,222 | 0.829 | 0.832 |
| long_ensemble | weekday | 134,688 | 1,223 | 0.829 | 0.828 |
| seasonal_curve | weekday | 134,688 | 1,282 | 0.870 | 0.801 |
| ridge_long | weekday | 122,304 | 1,498 | 0.996 | 0.859 |
| seasonal_naive | weekday | 134,688 | 1,474 | 1.000 | 0.808 |
| lgbm_long | weekend | 53,376 | 1,211 | 0.810 | 0.847 |
| long_ensemble | weekend | 53,376 | 1,255 | 0.840 | 0.823 |
| seasonal_curve | weekend | 53,376 | 1,389 | 0.930 | 0.770 |
| seasonal_naive | weekend | 53,376 | 1,494 | 1.000 | 0.819 |
| ridge_long | weekend | 48,480 | 1,552 | 1.029 | 0.849 |

## Regimes where a model loses to the baseline

| model | season | day_type | block_group | n | mae | naive_mae | rmae |
|---|---|---|---|---|---|---|---|
| ridge_long | winter | weekend | night | 3,360 | 670 | 364 | 1.838 |
| seasonal_curve | summer | weekend | morning | 1,752 | 1,442 | 1,008 | 1.431 |
| ridge_long | post_monsoon | weekday | solar | 8,256 | 1,498 | 1,062 | 1.411 |
| seasonal_curve | winter | weekend | night | 3,360 | 484 | 364 | 1.329 |
| ridge_long | winter | weekday | night | 8,736 | 547 | 413 | 1.326 |
| ridge_long | summer | weekend | morning | 1,308 | 1,317 | 1,047 | 1.258 |
| ridge_long | summer | weekday | solar | 8,416 | 656 | 522 | 1.257 |
| seasonal_curve | summer | weekday | morning | 4,332 | 1,392 | 1,108 | 1.256 |
| ridge_long | summer | weekday | morning | 3,156 | 1,453 | 1,230 | 1.181 |
| ridge_long | post_monsoon | weekend | solar | 3,264 | 1,518 | 1,289 | 1.178 |
| ridge_long | monsoon | weekday | solar | 15,360 | 1,063 | 927 | 1.147 |
| seasonal_curve | summer | weekday | solar | 11,552 | 575 | 517 | 1.112 |
| ridge_long | monsoon | weekend | evening_peak | 3,780 | 2,318 | 2,097 | 1.105 |
| ridge_long | post_monsoon | weekday | night | 8,256 | 1,852 | 1,699 | 1.090 |
| seasonal_curve | winter | weekday | night | 8,736 | 446 | 413 | 1.079 |
| long_ensemble | summer | weekend | morning | 1,752 | 1,079 | 1,008 | 1.071 |
| ridge_long | monsoon | weekend | night | 6,048 | 2,378 | 2,234 | 1.064 |
| ridge_long | summer | weekend | night | 3,488 | 1,940 | 1,825 | 1.063 |
| long_ensemble | summer | weekday | morning | 4,332 | 1,170 | 1,108 | 1.056 |
| seasonal_curve | summer | weekend | night | 4,672 | 1,952 | 1,873 | 1.042 |
| ridge_long | monsoon | weekend | morning | 2,268 | 1,790 | 1,734 | 1.033 |
| ridge_long | summer | weekend | evening_peak | 2,180 | 1,883 | 1,823 | 1.033 |
| seasonal_curve | summer | weekday | night | 11,552 | 2,073 | 2,011 | 1.031 |
| ridge_long | summer | weekend | solar | 3,488 | 766 | 748 | 1.024 |
| ridge_long | monsoon | weekend | solar | 6,048 | 1,193 | 1,180 | 1.011 |
| seasonal_curve | summer | weekend | solar | 4,672 | 715 | 709 | 1.009 |

## Each model's three weakest regimes

| model | season | day_type | block_group | n | mae | rmae |
|---|---|---|---|---|---|---|
| lgbm_long | summer | weekend | night | 4,672 | 1,871 | 0.999 |
| lgbm_long | summer | weekday | morning | 4,332 | 1,096 | 0.989 |
| lgbm_long | summer | weekday | solar | 11,552 | 499 | 0.965 |
| long_ensemble | summer | weekend | morning | 1,752 | 1,079 | 1.071 |
| long_ensemble | summer | weekday | morning | 4,332 | 1,170 | 1.056 |
| long_ensemble | summer | weekend | night | 4,672 | 1,857 | 0.992 |
| ridge_long | winter | weekend | night | 3,360 | 670 | 1.838 |
| ridge_long | post_monsoon | weekday | solar | 8,256 | 1,498 | 1.411 |
| ridge_long | winter | weekday | night | 8,736 | 547 | 1.326 |
| seasonal_curve | summer | weekend | morning | 1,752 | 1,442 | 1.431 |
| seasonal_curve | winter | weekend | night | 3,360 | 484 | 1.329 |
| seasonal_curve | summer | weekday | morning | 4,332 | 1,392 | 1.256 |

Runs: lgbm_long `a765a76dfa7c`, long_ensemble `2c549dabd438`, ridge_long `d6e817b19c1d`, seasonal_curve `c482009a2cbf`, seasonal_naive `d77a00baaf77`
