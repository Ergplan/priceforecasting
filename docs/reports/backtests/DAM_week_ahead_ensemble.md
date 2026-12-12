# Backtest: ensemble, DAM, week_ahead

Run `369eb4216831`. Issues 2024-12-01 to 2026-12-11 (741 issues, 49 refits). 497,952 block forecasts, of which 495,264 have a known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.

Scheduled issues with no forecast (not enough history): 0. Leakage audit: passed on 5 sampled issues.

`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows (below 1 beats the baseline). `coverage_10_90` is the share of outcomes between P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that cleared at the cap whose P90 reached 95% of the cap.

## Overall

| n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|
| 495,264 | 1,075 | 1,100 | 0.977 | 1,770 | 0.260 | 537 | 0.664 | 94,624 | 0.665 |

## By time of day

| block_group | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| evening_peak | 103,180 | 1,332 | 1,323 | 1.007 | 1,964 | 0.210 | 666 | 0.699 | 42,796 | 0.803 |
| morning | 61,908 | 1,199 | 1,249 | 0.960 | 1,881 | 0.250 | 600 | 0.647 | 11,249 | 0.590 |
| night | 165,088 | 1,317 | 1,357 | 0.971 | 2,157 | 0.234 | 659 | 0.647 | 38,332 | 0.547 |
| solar | 165,088 | 625 | 649 | 0.963 | 1,004 | 0.323 | 312 | 0.665 | 2,247 | 0.425 |

## By lead day

| lead | n | mae | naive_mae | rmae | rmse | smape | pinball_50 | coverage_10_90 | n_at_cap | cap_hit_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 71,040 | 870 | 1,071 | 0.812 | 1,471 | 0.219 | 435 | 0.712 | 13,533 | 0.734 |
| 3 | 70,944 | 932 | 1,072 | 0.869 | 1,563 | 0.233 | 466 | 0.686 | 13,527 | 0.717 |
| 4 | 70,848 | 1,113 | 1,073 | 1.037 | 1,820 | 0.268 | 556 | 0.663 | 13,524 | 0.653 |
| 5 | 70,752 | 1,126 | 1,074 | 1.049 | 1,838 | 0.271 | 563 | 0.658 | 13,517 | 0.647 |
| 6 | 70,656 | 1,138 | 1,074 | 1.059 | 1,855 | 0.273 | 569 | 0.653 | 13,509 | 0.644 |
| 7 | 70,560 | 1,154 | 1,075 | 1.074 | 1,872 | 0.276 | 577 | 0.646 | 13,507 | 0.638 |
| 8 | 70,464 | 1,192 | 1,265 | 0.942 | 1,923 | 0.283 | 596 | 0.628 | 13,507 | 0.620 |
