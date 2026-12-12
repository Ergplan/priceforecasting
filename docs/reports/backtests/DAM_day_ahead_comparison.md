# DAM day_ahead: models against the seasonal naive

Out-of-sample backtest figures, Rs/MWh. `rmae` below 1 beats the baseline on the same rows. `coverage_10_90` should be near 0.80.

## Overall

| model | n | mae | naive_mae | rmae | pinball_10 | pinball_50 | pinball_90 | coverage_10_90 | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| lgbm | 103,296 | 485 | 1,031 | 0.470 | 127 | 242 | 131 | 0.821 | 0.968 |
| ensemble | 103,296 | 529 | 1,031 | 0.513 | 135 | 265 | 139 | 0.775 | 0.849 |
| lear | 103,296 | 616 | 1,031 | 0.597 | 154 | 308 | 166 | 0.767 | 0.798 |
| seasonal_naive | 103,296 | 1,031 | 1,031 | 1.000 | 367 | 516 | 312 | 0.803 | 0.747 |

## By time of day

| model | block_group | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| lgbm | evening_peak | 21,520 | 649 | 0.500 | 0.860 |
| ensemble | evening_peak | 21,520 | 782 | 0.603 | 0.782 |
| lear | evening_peak | 21,520 | 971 | 0.749 | 0.775 |
| seasonal_naive | evening_peak | 21,520 | 1,297 | 1.000 | 0.802 |
| lgbm | morning | 12,912 | 530 | 0.486 | 0.835 |
| ensemble | morning | 12,912 | 554 | 0.507 | 0.771 |
| lear | morning | 12,912 | 621 | 0.569 | 0.758 |
| seasonal_naive | morning | 12,912 | 1,091 | 1.000 | 0.789 |
| lgbm | night | 34,432 | 479 | 0.385 | 0.818 |
| ensemble | night | 34,432 | 525 | 0.422 | 0.773 |
| lear | night | 34,432 | 606 | 0.488 | 0.774 |
| seasonal_naive | night | 34,432 | 1,243 | 1.000 | 0.794 |
| ensemble | solar | 34,432 | 366 | 0.580 | 0.772 |
| lgbm | solar | 34,432 | 371 | 0.587 | 0.793 |
| lear | solar | 34,432 | 400 | 0.634 | 0.760 |
| seasonal_naive | solar | 34,432 | 631 | 1.000 | 0.817 |

## By season

| model | season | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| lgbm | monsoon | 35,136 | 552 | 0.460 | 0.833 |
| ensemble | monsoon | 35,136 | 610 | 0.509 | 0.721 |
| lear | monsoon | 35,136 | 705 | 0.588 | 0.700 |
| seasonal_naive | monsoon | 35,136 | 1,198 | 1.000 | 0.763 |
| lgbm | post_monsoon | 17,568 | 455 | 0.501 | 0.858 |
| ensemble | post_monsoon | 17,568 | 476 | 0.524 | 0.772 |
| lear | post_monsoon | 17,568 | 541 | 0.595 | 0.758 |
| seasonal_naive | post_monsoon | 17,568 | 908 | 1.000 | 0.824 |
| lgbm | summer | 26,496 | 525 | 0.412 | 0.763 |
| ensemble | summer | 26,496 | 580 | 0.455 | 0.743 |
| lear | summer | 26,496 | 683 | 0.536 | 0.745 |
| seasonal_naive | summer | 26,496 | 1,273 | 1.000 | 0.750 |
| lgbm | winter | 24,096 | 364 | 0.594 | 0.840 |
| ensemble | winter | 24,096 | 395 | 0.645 | 0.888 |
| lear | winter | 24,096 | 466 | 0.761 | 0.897 |
| seasonal_naive | winter | 24,096 | 613 | 1.000 | 0.903 |

## By day type

| model | day_type | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| lgbm | weekday | 73,824 | 480 | 0.475 | 0.824 |
| ensemble | weekday | 73,824 | 521 | 0.516 | 0.783 |
| lear | weekday | 73,824 | 599 | 0.593 | 0.782 |
| seasonal_naive | weekday | 73,824 | 1,010 | 1.000 | 0.808 |
| lgbm | weekend | 29,472 | 497 | 0.458 | 0.813 |
| ensemble | weekend | 29,472 | 550 | 0.506 | 0.753 |
| lear | weekend | 29,472 | 656 | 0.604 | 0.730 |
| seasonal_naive | weekend | 29,472 | 1,086 | 1.000 | 0.790 |

## Regimes where a model loses to the baseline

| model | season | day_type | block_group | n | mae | naive_mae | rmae |
|---|---|---|---|---|---|---|---|
| lear | winter | weekend | evening_peak | 1,380 | 961 | 871 | 1.103 |

## Each model's three weakest regimes

| model | season | day_type | block_group | n | mae | rmae |
|---|---|---|---|---|---|---|
| ensemble | winter | weekend | evening_peak | 1,380 | 772 | 0.885 |
| ensemble | post_monsoon | weekend | evening_peak | 1,060 | 883 | 0.755 |
| ensemble | winter | weekday | evening_peak | 3,640 | 611 | 0.704 |
| lear | winter | weekend | evening_peak | 1,380 | 961 | 1.103 |
| lear | post_monsoon | weekend | evening_peak | 1,060 | 1,111 | 0.950 |
| lear | monsoon | weekend | evening_peak | 2,100 | 1,292 | 0.894 |
| lgbm | winter | weekend | evening_peak | 1,380 | 664 | 0.763 |
| lgbm | post_monsoon | weekend | evening_peak | 1,060 | 728 | 0.622 |
| lgbm | winter | weekday | evening_peak | 3,640 | 535 | 0.616 |

Runs: ensemble `ff297d0236a4`, lear `45b1a52eaf8a`, lgbm `c753f30e4a92`, seasonal_naive `305db785ad3a`
