# GDAM year_ahead: models against the seasonal naive

Out-of-sample backtest figures, Rs/MWh. `rmae` below 1 beats the baseline on the same rows. `coverage_10_90` should be near 0.80.

## Overall

| model | n | mae | naive_mae | rmae | pinball_10 | pinball_50 | pinball_90 | coverage_10_90 | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| seasonal_curve | 1,900,704 | 1,508 | 1,528 | 0.987 | 284 | 754 | 532 | 0.647 | 0.451 |
| seasonal_naive | 1,900,704 | 1,528 | 1,528 | 1.000 | 359 | 764 | 514 | 0.743 | 0.441 |

## By time of day

| model | block_group | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| seasonal_curve | evening_peak | 395,980 | 1,931 | 0.979 | 0.720 |
| seasonal_naive | evening_peak | 395,980 | 1,972 | 1.000 | 0.734 |
| seasonal_curve | morning | 237,588 | 1,653 | 0.998 | 0.653 |
| seasonal_naive | morning | 237,588 | 1,655 | 1.000 | 0.766 |
| seasonal_naive | night | 633,568 | 1,825 | 1.000 | 0.737 |
| seasonal_curve | night | 633,568 | 1,841 | 1.009 | 0.639 |
| seasonal_curve | solar | 633,568 | 858 | 0.947 | 0.607 |
| seasonal_naive | solar | 633,568 | 906 | 1.000 | 0.746 |

## By season

| model | season | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| seasonal_curve | monsoon | 672,768 | 1,665 | 0.960 | 0.621 |
| seasonal_naive | monsoon | 672,768 | 1,734 | 1.000 | 0.707 |
| seasonal_curve | post_monsoon | 371,424 | 1,613 | 0.887 | 0.624 |
| seasonal_naive | post_monsoon | 371,424 | 1,818 | 1.000 | 0.700 |
| seasonal_naive | summer | 445,536 | 1,415 | 1.000 | 0.744 |
| seasonal_curve | summer | 445,536 | 1,601 | 1.131 | 0.598 |
| seasonal_naive | winter | 410,976 | 1,051 | 1.000 | 0.839 |
| seasonal_curve | winter | 410,976 | 1,057 | 1.006 | 0.764 |

## By day type

| model | day_type | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| seasonal_curve | weekday | 1,357,824 | 1,525 | 0.992 | 0.642 |
| seasonal_naive | weekday | 1,357,824 | 1,537 | 1.000 | 0.730 |
| seasonal_curve | weekend | 542,880 | 1,466 | 0.974 | 0.659 |
| seasonal_naive | weekend | 542,880 | 1,505 | 1.000 | 0.775 |

## Regimes where a model loses to the baseline

| model | season | day_type | block_group | n | mae | naive_mae | rmae |
|---|---|---|---|---|---|---|---|
| seasonal_curve | summer | weekday | solar | 105,120 | 662 | 506 | 1.308 |
| seasonal_curve | summer | weekday | morning | 39,420 | 1,609 | 1,364 | 1.180 |
| seasonal_curve | summer | weekday | night | 105,120 | 2,274 | 1,947 | 1.168 |
| seasonal_curve | summer | weekend | morning | 16,272 | 1,526 | 1,318 | 1.158 |
| seasonal_curve | winter | weekday | evening_peak | 62,060 | 1,729 | 1,528 | 1.131 |
| seasonal_curve | summer | weekend | solar | 43,392 | 692 | 639 | 1.084 |
| seasonal_curve | summer | weekday | evening_peak | 65,700 | 2,289 | 2,123 | 1.078 |
| seasonal_curve | winter | weekday | night | 99,296 | 647 | 606 | 1.069 |
| seasonal_curve | winter | weekday | morning | 37,236 | 1,849 | 1,737 | 1.065 |
| seasonal_curve | summer | weekend | night | 43,392 | 1,987 | 1,882 | 1.056 |
| seasonal_curve | monsoon | weekend | night | 63,776 | 2,357 | 2,241 | 1.052 |
| seasonal_curve | summer | weekend | evening_peak | 27,120 | 1,842 | 1,792 | 1.027 |
| seasonal_curve | winter | weekend | evening_peak | 23,560 | 1,642 | 1,608 | 1.021 |
| seasonal_curve | monsoon | weekend | evening_peak | 39,860 | 1,882 | 1,867 | 1.008 |

## Each model's three weakest regimes

| model | season | day_type | block_group | n | mae | rmae |
|---|---|---|---|---|---|---|
| seasonal_curve | summer | weekday | solar | 105,120 | 662 | 1.308 |
| seasonal_curve | summer | weekday | morning | 39,420 | 1,609 | 1.180 |
| seasonal_curve | summer | weekday | night | 105,120 | 2,274 | 1.168 |

Runs: seasonal_curve `d70d56629e7d`, seasonal_naive `a57138f68be5`
