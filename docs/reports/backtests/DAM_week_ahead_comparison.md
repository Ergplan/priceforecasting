# DAM week_ahead: models against the seasonal naive

Out-of-sample backtest figures, Rs/MWh. `rmae` below 1 beats the baseline on the same rows. `coverage_10_90` should be near 0.80.

## Overall

| model | n | mae | naive_mae | rmae | pinball_10 | pinball_50 | pinball_90 | coverage_10_90 | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| lgbm | 495,936 | 1,031 | 1,101 | 0.937 | 277 | 515 | 245 | 0.781 | 0.879 |
| ensemble | 495,264 | 1,075 | 1,100 | 0.977 | 263 | 537 | 289 | 0.664 | 0.665 |
| seasonal_naive | 495,936 | 1,101 | 1,101 | 1.000 | 387 | 550 | 334 | 0.776 | 0.723 |
| lear | 495,264 | 1,180 | 1,100 | 1.073 | 263 | 590 | 358 | 0.666 | 0.633 |

## By time of day

| model | block_group | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| lgbm | evening_peak | 103,320 | 1,199 | 0.905 | 0.829 |
| seasonal_naive | evening_peak | 103,320 | 1,324 | 1.000 | 0.791 |
| ensemble | evening_peak | 103,180 | 1,332 | 1.007 | 0.699 |
| lear | evening_peak | 103,180 | 1,538 | 1.163 | 0.708 |
| ensemble | morning | 61,908 | 1,199 | 0.960 | 0.647 |
| lgbm | morning | 61,992 | 1,218 | 0.975 | 0.787 |
| seasonal_naive | morning | 61,992 | 1,250 | 1.000 | 0.740 |
| lear | morning | 61,908 | 1,257 | 1.007 | 0.649 |
| lgbm | night | 165,312 | 1,274 | 0.939 | 0.752 |
| ensemble | night | 165,088 | 1,317 | 0.971 | 0.647 |
| seasonal_naive | night | 165,312 | 1,356 | 1.000 | 0.773 |
| lear | night | 165,088 | 1,421 | 1.047 | 0.664 |
| lgbm | solar | 165,312 | 612 | 0.943 | 0.776 |
| ensemble | solar | 165,088 | 625 | 0.963 | 0.665 |
| seasonal_naive | solar | 165,312 | 649 | 1.000 | 0.782 |
| lear | solar | 165,088 | 686 | 1.058 | 0.647 |

## By season

| model | season | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| seasonal_naive | monsoon | 163,968 | 1,263 | 1.000 | 0.738 |
| lgbm | monsoon | 163,968 | 1,326 | 1.050 | 0.773 |
| ensemble | monsoon | 163,968 | 1,350 | 1.069 | 0.581 |
| lear | monsoon | 163,968 | 1,430 | 1.133 | 0.582 |
| lgbm | post_monsoon | 81,984 | 1,032 | 0.973 | 0.796 |
| seasonal_naive | post_monsoon | 81,984 | 1,060 | 1.000 | 0.789 |
| ensemble | post_monsoon | 81,984 | 1,120 | 1.057 | 0.635 |
| lear | post_monsoon | 81,984 | 1,256 | 1.185 | 0.614 |
| lgbm | summer | 123,648 | 1,094 | 0.766 | 0.699 |
| ensemble | summer | 123,648 | 1,119 | 0.784 | 0.621 |
| lear | summer | 123,648 | 1,214 | 0.851 | 0.644 |
| seasonal_naive | summer | 123,648 | 1,428 | 1.000 | 0.688 |
| lgbm | winter | 126,336 | 586 | 0.982 | 0.861 |
| seasonal_naive | winter | 126,336 | 597 | 1.000 | 0.902 |
| ensemble | winter | 125,664 | 642 | 1.083 | 0.832 |
| lear | winter | 125,664 | 770 | 1.299 | 0.830 |

## By day type

| model | day_type | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| lgbm | weekday | 353,760 | 998 | 0.936 | 0.790 |
| ensemble | weekday | 353,760 | 1,052 | 0.986 | 0.677 |
| seasonal_naive | weekday | 353,760 | 1,067 | 1.000 | 0.783 |
| lear | weekday | 353,760 | 1,162 | 1.089 | 0.685 |
| lgbm | weekend | 142,176 | 1,112 | 0.939 | 0.757 |
| ensemble | weekend | 141,504 | 1,131 | 0.955 | 0.631 |
| seasonal_naive | weekend | 142,176 | 1,184 | 1.000 | 0.756 |
| lear | weekend | 141,504 | 1,224 | 1.034 | 0.617 |

## Regimes where a model loses to the baseline

| model | season | day_type | block_group | n | mae | naive_mae | rmae |
|---|---|---|---|---|---|---|---|
| lear | winter | weekend | evening_peak | 7,220 | 1,174 | 809 | 1.452 |
| lear | winter | weekday | night | 30,336 | 391 | 272 | 1.436 |
| lear | post_monsoon | weekday | night | 19,264 | 1,357 | 955 | 1.421 |
| lear | winter | weekend | night | 11,552 | 378 | 269 | 1.407 |
| lear | post_monsoon | weekend | evening_peak | 5,040 | 1,644 | 1,189 | 1.383 |
| lear | winter | weekday | solar | 30,336 | 705 | 518 | 1.361 |
| lear | monsoon | weekday | evening_peak | 24,500 | 1,588 | 1,228 | 1.294 |
| lear | winter | weekend | morning | 4,332 | 1,530 | 1,189 | 1.287 |
| lear | winter | weekday | evening_peak | 18,960 | 1,121 | 884 | 1.269 |
| lear | monsoon | weekend | evening_peak | 9,660 | 1,980 | 1,580 | 1.253 |
| ensemble | post_monsoon | weekday | night | 19,264 | 1,188 | 955 | 1.244 |
| lgbm | monsoon | weekday | morning | 14,700 | 1,265 | 1,023 | 1.236 |
| ensemble | winter | weekend | evening_peak | 7,220 | 981 | 809 | 1.213 |
| lear | post_monsoon | weekend | night | 8,064 | 1,289 | 1,073 | 1.202 |
| lear | winter | weekend | solar | 11,552 | 565 | 486 | 1.162 |
| ensemble | post_monsoon | weekend | evening_peak | 5,040 | 1,378 | 1,189 | 1.159 |
| lear | winter | weekday | morning | 11,376 | 1,434 | 1,238 | 1.159 |
| ensemble | monsoon | weekday | morning | 14,700 | 1,184 | 1,023 | 1.157 |
| lear | monsoon | weekday | night | 39,200 | 2,004 | 1,739 | 1.153 |
| ensemble | post_monsoon | weekend | night | 8,064 | 1,236 | 1,073 | 1.152 |
| lgbm | post_monsoon | weekend | night | 8,064 | 1,227 | 1,073 | 1.143 |
| ensemble | monsoon | weekend | evening_peak | 9,660 | 1,778 | 1,580 | 1.126 |
| lear | monsoon | weekday | morning | 14,700 | 1,148 | 1,023 | 1.122 |
| lgbm | post_monsoon | weekday | night | 19,264 | 1,068 | 955 | 1.118 |
| lear | post_monsoon | weekend | morning | 3,024 | 1,407 | 1,259 | 1.117 |
| ensemble | winter | weekday | solar | 30,336 | 574 | 518 | 1.109 |
| lear | post_monsoon | weekday | morning | 7,224 | 1,383 | 1,251 | 1.106 |
| ensemble | monsoon | weekday | evening_peak | 24,500 | 1,352 | 1,228 | 1.101 |
| ensemble | winter | weekend | morning | 4,332 | 1,297 | 1,189 | 1.092 |
| ensemble | monsoon | weekday | night | 39,200 | 1,897 | 1,739 | 1.091 |
| ensemble | winter | weekday | evening_peak | 18,960 | 963 | 884 | 1.090 |
| lear | post_monsoon | weekday | evening_peak | 12,040 | 1,684 | 1,549 | 1.087 |
| lear | monsoon | weekday | solar | 39,200 | 705 | 649 | 1.086 |
| lear | post_monsoon | weekend | solar | 8,064 | 880 | 811 | 1.084 |
| lgbm | winter | weekend | evening_peak | 7,360 | 899 | 835 | 1.077 |
| lgbm | monsoon | weekend | night | 15,456 | 2,208 | 2,057 | 1.073 |
| ensemble | winter | weekday | night | 30,336 | 290 | 272 | 1.066 |
| lgbm | post_monsoon | weekend | morning | 3,024 | 1,342 | 1,259 | 1.066 |
| ensemble | post_monsoon | weekend | morning | 3,024 | 1,340 | 1,259 | 1.064 |
| lgbm | monsoon | weekday | night | 39,200 | 1,845 | 1,739 | 1.061 |
| lgbm | monsoon | weekend | evening_peak | 9,660 | 1,664 | 1,580 | 1.053 |
| lear | post_monsoon | weekday | solar | 19,264 | 858 | 820 | 1.047 |
| ensemble | winter | weekday | morning | 11,376 | 1,288 | 1,238 | 1.040 |
| ensemble | winter | weekend | night | 11,552 | 279 | 269 | 1.037 |
| lgbm | monsoon | weekend | morning | 5,796 | 1,499 | 1,450 | 1.034 |
| ensemble | monsoon | weekend | night | 15,456 | 2,112 | 2,057 | 1.027 |
| lgbm | winter | weekend | morning | 4,416 | 1,229 | 1,200 | 1.024 |
| lear | monsoon | weekend | solar | 15,456 | 848 | 832 | 1.020 |
| ensemble | post_monsoon | weekend | solar | 8,064 | 825 | 811 | 1.017 |
| lear | monsoon | weekend | night | 15,456 | 2,089 | 2,057 | 1.016 |
| ensemble | monsoon | weekday | solar | 39,200 | 658 | 649 | 1.014 |
| lgbm | monsoon | weekday | solar | 39,200 | 657 | 649 | 1.013 |
| lgbm | monsoon | weekend | solar | 15,456 | 841 | 832 | 1.012 |
| ensemble | winter | weekend | solar | 11,552 | 487 | 486 | 1.003 |
| lgbm | post_monsoon | weekend | evening_peak | 5,040 | 1,190 | 1,189 | 1.001 |

## Each model's three weakest regimes

| model | season | day_type | block_group | n | mae | rmae |
|---|---|---|---|---|---|---|
| ensemble | post_monsoon | weekday | night | 19,264 | 1,188 | 1.244 |
| ensemble | winter | weekend | evening_peak | 7,220 | 981 | 1.213 |
| ensemble | post_monsoon | weekend | evening_peak | 5,040 | 1,378 | 1.159 |
| lear | winter | weekend | evening_peak | 7,220 | 1,174 | 1.452 |
| lear | winter | weekday | night | 30,336 | 391 | 1.436 |
| lear | post_monsoon | weekday | night | 19,264 | 1,357 | 1.421 |
| lgbm | monsoon | weekday | morning | 14,700 | 1,265 | 1.236 |
| lgbm | post_monsoon | weekend | night | 8,064 | 1,227 | 1.143 |
| lgbm | post_monsoon | weekday | night | 19,264 | 1,068 | 1.118 |

Runs: ensemble `369eb4216831`, lear `cdacf5107d81`, lgbm `347baad69bc4`, seasonal_naive `55521c7798dd`
