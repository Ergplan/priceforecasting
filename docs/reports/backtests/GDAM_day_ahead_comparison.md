# GDAM day_ahead: models against the seasonal naive

Out-of-sample backtest figures, Rs/MWh. `rmae` below 1 beats the baseline on the same rows. `coverage_10_90` should be near 0.80.

## Overall

| model | n | mae | naive_mae | rmae | pinball_10 | pinball_50 | pinball_90 | coverage_10_90 | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| lgbm | 103,296 | 444 | 1,007 | 0.441 | 104 | 222 | 154 | 0.826 | 0.956 |
| lgbm_spread | 103,296 | 469 | 1,007 | 0.465 | 110 | 234 | 120 | 0.825 | 0.947 |
| ensemble | 103,296 | 478 | 1,007 | 0.475 | 114 | 239 | 146 | 0.778 | 0.876 |
| lear | 103,296 | 547 | 1,007 | 0.543 | 136 | 273 | 156 | 0.760 | 0.838 |
| seasonal_naive | 103,296 | 1,007 | 1,007 | 1.000 | 346 | 504 | 297 | 0.797 | 0.754 |

## By time of day

| model | block_group | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| lgbm | evening_peak | 21,520 | 536 | 0.435 | 0.871 |
| lgbm_spread | evening_peak | 21,520 | 571 | 0.463 | 0.875 |
| ensemble | evening_peak | 21,520 | 626 | 0.507 | 0.799 |
| lear | evening_peak | 21,520 | 755 | 0.612 | 0.783 |
| seasonal_naive | evening_peak | 21,520 | 1,234 | 1.000 | 0.799 |
| lgbm | morning | 12,912 | 547 | 0.494 | 0.841 |
| ensemble | morning | 12,912 | 580 | 0.525 | 0.769 |
| lgbm_spread | morning | 12,912 | 585 | 0.529 | 0.826 |
| lear | morning | 12,912 | 655 | 0.592 | 0.745 |
| seasonal_naive | morning | 12,912 | 1,107 | 1.000 | 0.782 |
| lgbm | night | 34,432 | 463 | 0.379 | 0.819 |
| lgbm_spread | night | 34,432 | 481 | 0.394 | 0.835 |
| ensemble | night | 34,432 | 499 | 0.409 | 0.792 |
| lear | night | 34,432 | 565 | 0.463 | 0.772 |
| seasonal_naive | night | 34,432 | 1,221 | 1.000 | 0.789 |
| ensemble | solar | 34,432 | 327 | 0.533 | 0.753 |
| lgbm | solar | 34,432 | 328 | 0.534 | 0.800 |
| lgbm_spread | solar | 34,432 | 349 | 0.567 | 0.782 |
| lear | solar | 34,432 | 357 | 0.581 | 0.740 |
| seasonal_naive | solar | 34,432 | 615 | 1.000 | 0.808 |

## By season

| model | season | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| lgbm | monsoon | 35,136 | 500 | 0.410 | 0.844 |
| lgbm_spread | monsoon | 35,136 | 521 | 0.427 | 0.830 |
| ensemble | monsoon | 35,136 | 541 | 0.443 | 0.733 |
| lear | monsoon | 35,136 | 611 | 0.501 | 0.708 |
| seasonal_naive | monsoon | 35,136 | 1,221 | 1.000 | 0.746 |
| lgbm | post_monsoon | 17,568 | 411 | 0.470 | 0.859 |
| ensemble | post_monsoon | 17,568 | 428 | 0.490 | 0.803 |
| lgbm_spread | post_monsoon | 17,568 | 436 | 0.499 | 0.800 |
| lear | post_monsoon | 17,568 | 478 | 0.547 | 0.764 |
| seasonal_naive | post_monsoon | 17,568 | 874 | 1.000 | 0.821 |
| lgbm | summer | 26,496 | 472 | 0.395 | 0.802 |
| lgbm_spread | summer | 26,496 | 502 | 0.420 | 0.824 |
| ensemble | summer | 26,496 | 518 | 0.433 | 0.741 |
| lear | summer | 26,496 | 602 | 0.503 | 0.726 |
| seasonal_naive | summer | 26,496 | 1,196 | 1.000 | 0.748 |
| lgbm | winter | 24,096 | 354 | 0.606 | 0.803 |
| lgbm_spread | winter | 24,096 | 378 | 0.647 | 0.836 |
| ensemble | winter | 24,096 | 380 | 0.651 | 0.863 |
| lear | winter | 24,096 | 441 | 0.755 | 0.872 |
| seasonal_naive | winter | 24,096 | 584 | 1.000 | 0.906 |

## By day type

| model | day_type | n | mae | rmae | coverage_10_90 |
|---|---|---|---|---|---|
| lgbm | weekday | 73,824 | 427 | 0.429 | 0.836 |
| lgbm_spread | weekday | 73,824 | 457 | 0.458 | 0.825 |
| ensemble | weekday | 73,824 | 458 | 0.460 | 0.793 |
| lear | weekday | 73,824 | 519 | 0.521 | 0.783 |
| seasonal_naive | weekday | 73,824 | 997 | 1.000 | 0.796 |
| lgbm | weekend | 29,472 | 484 | 0.469 | 0.801 |
| lgbm_spread | weekend | 29,472 | 498 | 0.482 | 0.823 |
| ensemble | weekend | 29,472 | 529 | 0.512 | 0.739 |
| lear | weekend | 29,472 | 616 | 0.596 | 0.704 |
| seasonal_naive | weekend | 29,472 | 1,033 | 1.000 | 0.798 |

## Regimes where a model loses to the baseline

| model | season | day_type | block_group | n | mae | naive_mae | rmae |
|---|---|---|---|---|---|---|---|
| lear | winter | weekend | evening_peak | 1,380 | 891 | 828 | 1.076 |

## Each model's three weakest regimes

| model | season | day_type | block_group | n | mae | rmae |
|---|---|---|---|---|---|---|
| ensemble | winter | weekend | evening_peak | 1,380 | 754 | 0.911 |
| ensemble | winter | weekend | night | 2,208 | 209 | 0.825 |
| ensemble | winter | weekend | morning | 828 | 767 | 0.813 |
| lear | winter | weekend | evening_peak | 1,380 | 891 | 1.076 |
| lear | winter | weekend | morning | 828 | 896 | 0.950 |
| lear | winter | weekend | night | 2,208 | 214 | 0.846 |
| lgbm | winter | weekend | night | 2,208 | 230 | 0.908 |
| lgbm | winter | weekend | evening_peak | 1,380 | 659 | 0.796 |
| lgbm | winter | weekend | morning | 828 | 737 | 0.781 |
| lgbm_spread | winter | weekend | night | 2,208 | 214 | 0.844 |
| lgbm_spread | winter | weekend | morning | 828 | 756 | 0.801 |
| lgbm_spread | winter | weekend | evening_peak | 1,380 | 646 | 0.780 |

Runs: ensemble `96c1de91cf02`, lear `2f7f6f7f8f19`, lgbm `9852db17ad0b`, lgbm_spread `94d3a78d02e5`, seasonal_naive `e86dcc402527`
