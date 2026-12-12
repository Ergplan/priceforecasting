# GDAM week_ahead: models against the seasonal naive

Out-of-sample backtest figures, Rs/MWh. `rmae` below 1 beats the baseline on the same rows. `coverage_10_90` should be near 0.80.

## Overall

| model | n | mae | naive_mae | rmae | pinball_10 | pinball_50 | pinball_90 | coverage_10_90 | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| lgbm | 495,264 | 960 | 1,054 | 0.912 | 260 | 480 | 233 | 0.650 | 0.859 |
| ensemble | 495,264 | 978 | 1,054 | 0.928 | 234 | 489 | 264 | 0.672 | 0.705 |
| lear | 495,264 | 1,052 | 1,054 | 0.998 | 230 | 526 | 321 | 0.683 | 0.665 |
| seasonal_naive | 495,264 | 1,054 | 1,054 | 1.000 | 358 | 527 | 310 | 0.774 | 0.739 |

## By time of day

| model | block_group | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| lgbm | evening_peak | 103,180 | 1,110 | 0.896 | 0.767 |
| ensemble | evening_peak | 103,180 | 1,179 | 0.952 | 0.710 |
| seasonal_naive | evening_peak | 103,180 | 1,238 | 1.000 | 0.792 |
| lear | evening_peak | 103,180 | 1,309 | 1.057 | 0.714 |
| lgbm | morning | 61,908 | 1,153 | 0.904 | 0.663 |
| ensemble | morning | 61,908 | 1,154 | 0.904 | 0.666 |
| lear | morning | 61,908 | 1,221 | 0.956 | 0.668 |
| seasonal_naive | morning | 61,908 | 1,277 | 1.000 | 0.737 |
| lgbm | night | 165,088 | 1,169 | 0.910 | 0.643 |
| ensemble | night | 165,088 | 1,192 | 0.928 | 0.662 |
| lear | night | 165,088 | 1,274 | 0.993 | 0.690 |
| seasonal_naive | night | 165,088 | 1,284 | 1.000 | 0.770 |
| ensemble | solar | 165,088 | 573 | 0.918 | 0.660 |
| lgbm | solar | 165,088 | 586 | 0.939 | 0.579 |
| lear | solar | 165,088 | 606 | 0.970 | 0.661 |
| seasonal_naive | solar | 165,088 | 624 | 1.000 | 0.781 |

## By season

| model | season | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| seasonal_naive | monsoon | 163,968 | 1,260 | 1.000 | 0.725 |
| lgbm | monsoon | 163,968 | 1,274 | 1.011 | 0.624 |
| ensemble | monsoon | 163,968 | 1,279 | 1.015 | 0.571 |
| lear | monsoon | 163,968 | 1,336 | 1.061 | 0.573 |
| lgbm | post_monsoon | 81,984 | 907 | 0.912 | 0.644 |
| ensemble | post_monsoon | 81,984 | 925 | 0.930 | 0.674 |
| seasonal_naive | post_monsoon | 81,984 | 995 | 1.000 | 0.794 |
| lear | post_monsoon | 81,984 | 1,000 | 1.005 | 0.666 |
| lgbm | summer | 123,648 | 979 | 0.748 | 0.649 |
| ensemble | summer | 123,648 | 1,006 | 0.768 | 0.638 |
| lear | summer | 123,648 | 1,093 | 0.834 | 0.664 |
| seasonal_naive | summer | 123,648 | 1,310 | 1.000 | 0.694 |
| lgbm | winter | 125,664 | 568 | 0.995 | 0.690 |
| seasonal_naive | winter | 125,664 | 571 | 1.000 | 0.904 |
| ensemble | winter | 125,664 | 592 | 1.037 | 0.834 |
| lear | winter | 125,664 | 675 | 1.182 | 0.856 |

## By day type

| model | day_type | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| lgbm | weekday | 353,760 | 936 | 0.910 | 0.660 |
| ensemble | weekday | 353,760 | 960 | 0.933 | 0.679 |
| seasonal_naive | weekday | 353,760 | 1,029 | 1.000 | 0.777 |
| lear | weekday | 353,760 | 1,037 | 1.008 | 0.695 |
| lgbm | weekend | 141,504 | 1,022 | 0.916 | 0.625 |
| ensemble | weekend | 141,504 | 1,024 | 0.918 | 0.652 |
| lear | weekend | 141,504 | 1,089 | 0.976 | 0.652 |
| seasonal_naive | weekend | 141,504 | 1,115 | 1.000 | 0.766 |

## Regimes where a model loses to the baseline

| model | season | day_type | block_group | n | mae | naive_mae | rmae |
|---|---|---|---|---|---|---|---|
| lear | winter | weekday | night | 30,336 | 422 | 313 | 1.347 |
| lear | winter | weekend | evening_peak | 7,220 | 1,115 | 832 | 1.340 |
| lear | winter | weekend | night | 11,552 | 312 | 240 | 1.298 |
| lear | winter | weekend | morning | 4,332 | 1,326 | 1,055 | 1.257 |
| lear | winter | weekday | evening_peak | 18,960 | 959 | 810 | 1.185 |
| lear | winter | weekend | solar | 11,552 | 523 | 445 | 1.176 |
| lear | post_monsoon | weekend | evening_peak | 5,040 | 1,368 | 1,169 | 1.170 |
| ensemble | winter | weekend | evening_peak | 7,220 | 968 | 832 | 1.163 |
| lear | monsoon | weekday | night | 39,200 | 1,862 | 1,631 | 1.142 |
| lear | monsoon | weekday | evening_peak | 24,500 | 1,451 | 1,292 | 1.123 |
| ensemble | winter | weekend | morning | 4,332 | 1,166 | 1,055 | 1.105 |
| lear | monsoon | weekend | evening_peak | 9,660 | 1,723 | 1,561 | 1.104 |
| lear | post_monsoon | weekday | night | 19,264 | 1,002 | 914 | 1.096 |
| ensemble | monsoon | weekday | night | 39,200 | 1,786 | 1,631 | 1.095 |
| lgbm | monsoon | weekday | night | 39,200 | 1,763 | 1,631 | 1.081 |
| lear | winter | weekday | morning | 11,376 | 1,317 | 1,222 | 1.077 |
| ensemble | winter | weekday | night | 30,336 | 334 | 313 | 1.065 |
| lear | winter | weekday | solar | 30,336 | 510 | 480 | 1.062 |
| ensemble | winter | weekday | evening_peak | 18,960 | 853 | 810 | 1.053 |
| lgbm | winter | weekend | morning | 4,332 | 1,111 | 1,055 | 1.053 |
| lgbm | winter | weekend | evening_peak | 7,220 | 875 | 832 | 1.051 |
| ensemble | winter | weekend | solar | 11,552 | 465 | 445 | 1.045 |
| ensemble | post_monsoon | weekend | evening_peak | 5,040 | 1,212 | 1,169 | 1.037 |
| lear | post_monsoon | weekend | solar | 8,064 | 695 | 676 | 1.028 |
| ensemble | monsoon | weekday | evening_peak | 24,500 | 1,322 | 1,292 | 1.023 |
| lgbm | monsoon | weekend | night | 15,456 | 2,032 | 1,993 | 1.019 |
| lgbm | winter | weekend | solar | 11,552 | 453 | 445 | 1.017 |
| ensemble | monsoon | weekend | evening_peak | 9,660 | 1,587 | 1,561 | 1.017 |
| lear | monsoon | weekday | morning | 14,700 | 1,222 | 1,206 | 1.013 |
| ensemble | winter | weekend | night | 11,552 | 242 | 240 | 1.008 |
| lgbm | winter | weekend | night | 11,552 | 241 | 240 | 1.003 |

## Each model's three weakest regimes

| model | season | day_type | block_group | n | mae | rmae |
|---|---|---|---|---|---|---|
| ensemble | winter | weekend | evening_peak | 7,220 | 968 | 1.163 |
| ensemble | winter | weekend | morning | 4,332 | 1,166 | 1.105 |
| ensemble | monsoon | weekday | night | 39,200 | 1,786 | 1.095 |
| lear | winter | weekday | night | 30,336 | 422 | 1.347 |
| lear | winter | weekend | evening_peak | 7,220 | 1,115 | 1.340 |
| lear | winter | weekend | night | 11,552 | 312 | 1.298 |
| lgbm | monsoon | weekday | night | 39,200 | 1,763 | 1.081 |
| lgbm | winter | weekend | morning | 4,332 | 1,111 | 1.053 |
| lgbm | winter | weekend | evening_peak | 7,220 | 875 | 1.051 |

Runs: ensemble `7e19442c695f`, lear `2af8410c0039`, lgbm `2ef45d4a4ddd`, seasonal_naive `dd31c2e7bf3d`
