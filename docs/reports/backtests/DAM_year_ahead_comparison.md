# DAM year_ahead: models against the seasonal naive

Out-of-sample backtest figures, Rs/MWh. `rmae` below 1 beats the baseline on the same rows. `coverage_10_90` should be near 0.80.

## Overall

| model | n | mae | naive_mae | rmae | pinball_10 | pinball_50 | pinball_90 | coverage_10_90 | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| long_ensemble | 1,903,008 | 1,509 | 1,570 | 0.961 | 315 | 754 | 591 | 0.558 | 0.338 |
| lgbm_long | 1,903,008 | 1,512 | 1,570 | 0.964 | 426 | 756 | 647 | 0.486 | 0.370 |
| seasonal_curve | 1,903,008 | 1,565 | 1,570 | 0.997 | 284 | 783 | 561 | 0.635 | 0.434 |
| seasonal_naive | 1,903,008 | 1,570 | 1,570 | 1.000 | 352 | 785 | 558 | 0.755 | 0.425 |
| ridge_long | 1,903,008 | 2,001 | 1,570 | 1.275 | 692 | 1,000 | 687 | 0.538 | 0.371 |

## By time of day

| model | block_group | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| lgbm_long | evening_peak | 396,460 | 1,849 | 0.872 | 0.535 |
| long_ensemble | evening_peak | 396,460 | 1,925 | 0.908 | 0.566 |
| seasonal_curve | evening_peak | 396,460 | 2,076 | 0.979 | 0.717 |
| seasonal_naive | evening_peak | 396,460 | 2,121 | 1.000 | 0.745 |
| ridge_long | evening_peak | 396,460 | 2,309 | 1.088 | 0.563 |
| long_ensemble | morning | 237,876 | 1,727 | 0.988 | 0.540 |
| seasonal_naive | morning | 237,876 | 1,749 | 1.000 | 0.759 |
| seasonal_curve | morning | 237,876 | 1,760 | 1.006 | 0.627 |
| lgbm_long | morning | 237,876 | 1,773 | 1.014 | 0.434 |
| ridge_long | morning | 237,876 | 2,181 | 1.247 | 0.477 |
| seasonal_naive | night | 634,336 | 1,829 | 1.000 | 0.733 |
| long_ensemble | night | 634,336 | 1,835 | 1.003 | 0.552 |
| seasonal_curve | night | 634,336 | 1,861 | 1.018 | 0.634 |
| lgbm_long | night | 634,336 | 1,866 | 1.020 | 0.487 |
| ridge_long | night | 634,336 | 2,297 | 1.256 | 0.549 |
| long_ensemble | solar | 634,336 | 841 | 0.937 | 0.564 |
| lgbm_long | solar | 634,336 | 851 | 0.947 | 0.473 |
| seasonal_curve | solar | 634,336 | 877 | 0.977 | 0.588 |
| seasonal_naive | solar | 634,336 | 898 | 1.000 | 0.781 |
| ridge_long | solar | 634,336 | 1,443 | 1.607 | 0.534 |

## By season

| model | season | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| long_ensemble | monsoon | 672,768 | 1,717 | 0.954 | 0.502 |
| seasonal_curve | monsoon | 672,768 | 1,735 | 0.964 | 0.609 |
| lgbm_long | monsoon | 672,768 | 1,757 | 0.976 | 0.427 |
| seasonal_naive | monsoon | 672,768 | 1,800 | 1.000 | 0.714 |
| ridge_long | monsoon | 672,768 | 2,121 | 1.178 | 0.518 |
| seasonal_curve | post_monsoon | 371,424 | 1,701 | 0.926 | 0.588 |
| long_ensemble | post_monsoon | 371,424 | 1,739 | 0.947 | 0.461 |
| lgbm_long | post_monsoon | 371,424 | 1,818 | 0.990 | 0.376 |
| seasonal_naive | post_monsoon | 371,424 | 1,837 | 1.000 | 0.720 |
| ridge_long | post_monsoon | 371,424 | 2,456 | 1.337 | 0.499 |
| lgbm_long | summer | 445,536 | 1,438 | 0.977 | 0.495 |
| seasonal_naive | summer | 445,536 | 1,473 | 1.000 | 0.755 |
| long_ensemble | summer | 445,536 | 1,501 | 1.020 | 0.557 |
| ridge_long | summer | 445,536 | 1,630 | 1.107 | 0.552 |
| seasonal_curve | summer | 445,536 | 1,644 | 1.116 | 0.593 |
| lgbm_long | winter | 413,280 | 919 | 0.869 | 0.670 |
| long_ensemble | winter | 413,280 | 972 | 0.919 | 0.735 |
| seasonal_naive | winter | 413,280 | 1,058 | 1.000 | 0.853 |
| seasonal_curve | winter | 413,280 | 1,082 | 1.023 | 0.765 |
| ridge_long | winter | 413,280 | 1,795 | 1.697 | 0.590 |

## By day type

| model | day_type | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| long_ensemble | weekday | 1,357,824 | 1,530 | 0.972 | 0.554 |
| lgbm_long | weekday | 1,357,824 | 1,538 | 0.977 | 0.486 |
| seasonal_curve | weekday | 1,357,824 | 1,572 | 0.998 | 0.635 |
| seasonal_naive | weekday | 1,357,824 | 1,575 | 1.000 | 0.742 |
| ridge_long | weekday | 1,357,824 | 1,993 | 1.265 | 0.544 |
| lgbm_long | weekend | 545,184 | 1,448 | 0.930 | 0.485 |
| long_ensemble | weekend | 545,184 | 1,457 | 0.936 | 0.565 |
| seasonal_curve | weekend | 545,184 | 1,548 | 0.995 | 0.635 |
| seasonal_naive | weekend | 545,184 | 1,556 | 1.000 | 0.785 |
| ridge_long | weekend | 545,184 | 2,020 | 1.298 | 0.522 |

## Regimes where a model loses to the baseline

| model | season | day_type | block_group | n | mae | naive_mae | rmae |
|---|---|---|---|---|---|---|---|
| ridge_long | winter | weekend | night | 38,464 | 1,650 | 467 | 3.533 |
| ridge_long | winter | weekday | night | 99,296 | 1,507 | 510 | 2.954 |
| ridge_long | winter | weekday | solar | 99,296 | 1,614 | 887 | 1.818 |
| ridge_long | post_monsoon | weekday | solar | 87,712 | 2,049 | 1,129 | 1.815 |
| ridge_long | post_monsoon | weekend | solar | 36,096 | 2,114 | 1,267 | 1.668 |
| ridge_long | winter | weekend | solar | 38,464 | 1,729 | 1,065 | 1.624 |
| ridge_long | monsoon | weekday | solar | 160,480 | 1,334 | 850 | 1.569 |
| ridge_long | summer | weekday | solar | 105,120 | 814 | 556 | 1.464 |
| ridge_long | monsoon | weekend | solar | 63,776 | 1,460 | 1,039 | 1.405 |
| ridge_long | post_monsoon | weekend | night | 36,096 | 2,562 | 1,888 | 1.357 |
| seasonal_curve | summer | weekend | morning | 16,272 | 1,416 | 1,073 | 1.320 |
| ridge_long | winter | weekday | evening_peak | 62,060 | 2,090 | 1,596 | 1.310 |
| ridge_long | post_monsoon | weekend | morning | 13,536 | 2,671 | 2,045 | 1.306 |
| ridge_long | post_monsoon | weekday | night | 87,712 | 2,539 | 1,979 | 1.283 |
| seasonal_curve | summer | weekday | morning | 39,420 | 1,551 | 1,210 | 1.282 |
| ridge_long | monsoon | weekend | morning | 23,916 | 2,165 | 1,692 | 1.280 |
| ridge_long | post_monsoon | weekday | morning | 32,892 | 2,755 | 2,175 | 1.267 |
| ridge_long | winter | weekday | morning | 37,236 | 2,332 | 1,847 | 1.262 |
| ridge_long | summer | weekday | morning | 39,420 | 1,505 | 1,210 | 1.244 |
| ridge_long | summer | weekend | morning | 16,272 | 1,325 | 1,073 | 1.236 |
| ridge_long | monsoon | weekday | morning | 60,180 | 2,301 | 1,895 | 1.215 |
| ridge_long | winter | weekend | morning | 14,424 | 2,366 | 1,964 | 1.205 |
| seasonal_curve | summer | weekday | solar | 105,120 | 669 | 556 | 1.203 |
| ridge_long | winter | weekend | evening_peak | 24,040 | 2,139 | 1,801 | 1.188 |
| ridge_long | summer | weekend | evening_peak | 27,120 | 2,115 | 1,829 | 1.156 |
| ridge_long | summer | weekend | solar | 43,392 | 925 | 800 | 1.156 |
| ridge_long | monsoon | weekend | night | 63,776 | 2,622 | 2,274 | 1.153 |
| seasonal_curve | summer | weekday | night | 105,120 | 2,341 | 2,036 | 1.150 |
| seasonal_curve | winter | weekday | night | 99,296 | 586 | 510 | 1.148 |
| ridge_long | monsoon | weekend | evening_peak | 39,860 | 2,472 | 2,159 | 1.145 |
| long_ensemble | summer | weekday | morning | 39,420 | 1,374 | 1,210 | 1.136 |
| ridge_long | post_monsoon | weekend | evening_peak | 22,560 | 2,820 | 2,489 | 1.133 |
| long_ensemble | summer | weekend | morning | 16,272 | 1,199 | 1,073 | 1.118 |
| ridge_long | monsoon | weekday | night | 160,480 | 2,813 | 2,555 | 1.101 |
| seasonal_curve | summer | weekend | night | 43,392 | 2,046 | 1,859 | 1.100 |
| seasonal_curve | winter | weekday | evening_peak | 62,060 | 1,749 | 1,596 | 1.096 |
| ridge_long | summer | weekend | night | 43,392 | 2,021 | 1,859 | 1.087 |
| long_ensemble | summer | weekday | solar | 105,120 | 601 | 556 | 1.082 |
| lgbm_long | summer | weekday | morning | 39,420 | 1,305 | 1,210 | 1.078 |
| ridge_long | post_monsoon | weekday | evening_peak | 54,820 | 2,748 | 2,563 | 1.072 |
| seasonal_curve | monsoon | weekend | night | 63,776 | 2,414 | 2,274 | 1.062 |
| lgbm_long | summer | weekday | solar | 105,120 | 590 | 556 | 1.061 |
| seasonal_curve | summer | weekend | solar | 43,392 | 849 | 800 | 1.061 |
| lgbm_long | post_monsoon | weekday | morning | 32,892 | 2,303 | 2,175 | 1.059 |
| lgbm_long | post_monsoon | weekday | solar | 87,712 | 1,192 | 1,129 | 1.056 |
| lgbm_long | monsoon | weekday | night | 160,480 | 2,692 | 2,555 | 1.054 |
| lgbm_long | monsoon | weekend | night | 63,776 | 2,377 | 2,274 | 1.045 |
| long_ensemble | summer | weekday | night | 105,120 | 2,126 | 2,036 | 1.044 |
| lgbm_long | summer | weekend | morning | 16,272 | 1,119 | 1,073 | 1.044 |
| ridge_long | summer | weekday | night | 105,120 | 2,119 | 2,036 | 1.040 |
| seasonal_curve | winter | weekday | morning | 37,236 | 1,919 | 1,847 | 1.038 |
| lgbm_long | monsoon | weekday | solar | 160,480 | 882 | 850 | 1.037 |
| lgbm_long | post_monsoon | weekend | night | 36,096 | 1,949 | 1,888 | 1.033 |
| lgbm_long | post_monsoon | weekend | morning | 13,536 | 2,112 | 2,045 | 1.033 |
| long_ensemble | monsoon | weekend | night | 63,776 | 2,344 | 2,274 | 1.031 |
| lgbm_long | monsoon | weekday | morning | 60,180 | 1,952 | 1,895 | 1.030 |
| long_ensemble | summer | weekend | night | 43,392 | 1,915 | 1,859 | 1.030 |
| seasonal_curve | monsoon | weekend | evening_peak | 39,860 | 2,221 | 2,159 | 1.029 |
| lgbm_long | post_monsoon | weekday | night | 87,712 | 2,032 | 1,979 | 1.026 |
| seasonal_curve | summer | weekend | evening_peak | 27,120 | 1,869 | 1,829 | 1.022 |
| seasonal_curve | summer | weekday | evening_peak | 65,700 | 2,367 | 2,336 | 1.013 |
| long_ensemble | post_monsoon | weekday | solar | 87,712 | 1,139 | 1,129 | 1.009 |
| lgbm_long | summer | weekend | night | 43,392 | 1,872 | 1,859 | 1.007 |
| long_ensemble | winter | weekday | night | 99,296 | 513 | 510 | 1.005 |
| long_ensemble | monsoon | weekday | night | 160,480 | 2,561 | 2,555 | 1.002 |
| long_ensemble | post_monsoon | weekday | morning | 32,892 | 2,178 | 2,175 | 1.002 |

## Each model's three weakest regimes

| model | season | day_type | block_group | n | mae | rmae |
|---|---|---|---|---|---|---|
| lgbm_long | summer | weekday | morning | 39,420 | 1,305 | 1.078 |
| lgbm_long | summer | weekday | solar | 105,120 | 590 | 1.061 |
| lgbm_long | post_monsoon | weekday | morning | 32,892 | 2,303 | 1.059 |
| long_ensemble | summer | weekday | morning | 39,420 | 1,374 | 1.136 |
| long_ensemble | summer | weekend | morning | 16,272 | 1,199 | 1.118 |
| long_ensemble | summer | weekday | solar | 105,120 | 601 | 1.082 |
| ridge_long | winter | weekend | night | 38,464 | 1,650 | 3.533 |
| ridge_long | winter | weekday | night | 99,296 | 1,507 | 2.954 |
| ridge_long | winter | weekday | solar | 99,296 | 1,614 | 1.818 |
| seasonal_curve | summer | weekend | morning | 16,272 | 1,416 | 1.320 |
| seasonal_curve | summer | weekday | morning | 39,420 | 1,551 | 1.282 |
| seasonal_curve | summer | weekday | solar | 105,120 | 669 | 1.203 |

Runs: lgbm_long `ddf24cb39aa7`, long_ensemble `35c97888bc20`, ridge_long `ade98497ad98`, seasonal_curve `906d2699c07d`, seasonal_naive `6d2e0386a59d`
