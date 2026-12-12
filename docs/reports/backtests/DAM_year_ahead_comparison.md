# DAM year_ahead: models against the seasonal naive

Out-of-sample backtest figures, Rs/MWh. `rmae` below 1 beats the baseline on the same rows. `coverage_10_90` should be near 0.80.

## Overall

| model | n | mae | naive_mae | rmae | pinball_10 | pinball_50 | pinball_90 | coverage_10_90 | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| seasonal_curve | 1,900,704 | 1,565 | 1,569 | 0.997 | 284 | 782 | 561 | 0.635 | 0.435 |
| seasonal_naive | 1,900,704 | 1,569 | 1,569 | 1.000 | 352 | 785 | 558 | 0.755 | 0.425 |

## By time of day

| model | block_group | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| seasonal_curve | evening_peak | 395,980 | 2,075 | 0.978 | 0.717 |
| seasonal_naive | evening_peak | 395,980 | 2,121 | 1.000 | 0.745 |
| seasonal_naive | morning | 237,588 | 1,745 | 1.000 | 0.760 |
| seasonal_curve | morning | 237,588 | 1,757 | 1.006 | 0.627 |
| seasonal_naive | night | 633,568 | 1,829 | 1.000 | 0.733 |
| seasonal_curve | night | 633,568 | 1,862 | 1.018 | 0.634 |
| seasonal_curve | solar | 633,568 | 877 | 0.976 | 0.588 |
| seasonal_naive | solar | 633,568 | 898 | 1.000 | 0.781 |

## By season

| model | season | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| seasonal_curve | monsoon | 672,768 | 1,735 | 0.964 | 0.609 |
| seasonal_naive | monsoon | 672,768 | 1,800 | 1.000 | 0.714 |
| seasonal_curve | post_monsoon | 371,424 | 1,701 | 0.926 | 0.588 |
| seasonal_naive | post_monsoon | 371,424 | 1,837 | 1.000 | 0.720 |
| seasonal_naive | summer | 445,536 | 1,473 | 1.000 | 0.755 |
| seasonal_curve | summer | 445,536 | 1,644 | 1.116 | 0.593 |
| seasonal_naive | winter | 410,976 | 1,053 | 1.000 | 0.854 |
| seasonal_curve | winter | 410,976 | 1,077 | 1.023 | 0.767 |

## By day type

| model | day_type | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| seasonal_curve | weekday | 1,357,824 | 1,572 | 0.998 | 0.635 |
| seasonal_naive | weekday | 1,357,824 | 1,575 | 1.000 | 0.742 |
| seasonal_curve | weekend | 542,880 | 1,546 | 0.994 | 0.635 |
| seasonal_naive | weekend | 542,880 | 1,555 | 1.000 | 0.786 |

## Regimes where a model loses to the baseline

| model | season | day_type | block_group | n | mae | naive_mae | rmae |
|---|---|---|---|---|---|---|---|
| seasonal_curve | summer | weekend | morning | 16,272 | 1,416 | 1,073 | 1.320 |
| seasonal_curve | summer | weekday | morning | 39,420 | 1,551 | 1,210 | 1.282 |
| seasonal_curve | summer | weekday | solar | 105,120 | 669 | 556 | 1.203 |
| seasonal_curve | summer | weekday | night | 105,120 | 2,341 | 2,036 | 1.150 |
| seasonal_curve | winter | weekday | night | 99,296 | 586 | 510 | 1.148 |
| seasonal_curve | summer | weekend | night | 43,392 | 2,046 | 1,859 | 1.100 |
| seasonal_curve | winter | weekday | evening_peak | 62,060 | 1,749 | 1,596 | 1.096 |
| seasonal_curve | monsoon | weekend | night | 63,776 | 2,414 | 2,274 | 1.062 |
| seasonal_curve | summer | weekend | solar | 43,392 | 849 | 800 | 1.061 |
| seasonal_curve | winter | weekday | morning | 37,236 | 1,919 | 1,847 | 1.038 |
| seasonal_curve | monsoon | weekend | evening_peak | 39,860 | 2,221 | 2,159 | 1.029 |
| seasonal_curve | summer | weekend | evening_peak | 27,120 | 1,869 | 1,829 | 1.022 |
| seasonal_curve | summer | weekday | evening_peak | 65,700 | 2,367 | 2,336 | 1.013 |
| seasonal_curve | winter | weekend | night | 37,696 | 446 | 443 | 1.009 |

## Each model's three weakest regimes

| model | season | day_type | block_group | n | mae | rmae |
|---|---|---|---|---|---|---|
| seasonal_curve | summer | weekend | morning | 16,272 | 1,416 | 1.320 |
| seasonal_curve | summer | weekday | morning | 39,420 | 1,551 | 1.282 |
| seasonal_curve | summer | weekday | solar | 105,120 | 669 | 1.203 |

Runs: seasonal_curve `47cf35e54afe`, seasonal_naive `7423c903f39a`
