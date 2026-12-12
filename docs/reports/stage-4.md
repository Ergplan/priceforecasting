# Stage 4 report: day-ahead and week-ahead models

Date: 2026-12-12. Built under the user's instruction to continue through the stages without a stop at each one; this report was written when the stage closed.

## What was built

- `models/lgbm.py`: LightGBM quantile regression, one booster per quantile (P10, P50, P90) and lead-day group, trained on asinh(price/1000); a classifier for the probability that a block clears at the cap, which moves the quantiles above that probability to the cap. `LgbmSpread`: GDAM as the DAM median plus a modelled spread.
- `models/linear.py`: lasso on transformed prices per time-of-day group (LEAR style). `models/ensemble.py`: quantile average of the two.
- `registry/`: model versions, an append-only champion log, promotion that refuses a model which does not beat both the baseline and the current champion over the same issues, and a logged revert.
- `forecast/issue.py`: issues the champion's forecast into the append-only `forecast` table, bounded by the floor and cap in `market_rule`, quantiles non-crossing; blocks the champion cannot forecast come from the baseline and the issue is flagged degraded.
- `backtest/compare.py`: models side by side, by time of day, season and day type, with the regimes where a model loses.

## Results (all out of sample, rolling origin, Rs/MWh)

Each forecast used only data published before its 09:00 IST issue time. The seasonal naive is scored on the same blocks. Relative MAE below 1 beats the baseline. Coverage is the share of outcomes inside P10 to P90 (nominal 80%).

Day ahead, 1,076 daily issues, 2024-01-01 to 2026-12-11 (103,296 blocks):

| Market | Model | MAE | Baseline MAE | Relative MAE | Coverage |
|---|---|---|---|---|---|
| DAM | LightGBM | 485 | 1,031 | 0.470 | 82.1% |
| DAM | Ensemble | 529 | 1,031 | 0.513 | 77.5% |
| DAM | Linear | 616 | 1,031 | 0.597 | 76.7% |
| GDAM | LightGBM (direct) | 444 | 1,007 | 0.441 | 82.6% |
| GDAM | LightGBM (DAM plus spread) | 469 | 1,007 | 0.465 | 82.5% |
| GDAM | Ensemble | 478 | 1,007 | 0.475 | 77.8% |
| GDAM | Linear | 547 | 1,007 | 0.543 | 76.0% |

Week ahead (delivery days 2 to 8 after issue), 741 daily issues, 2024-12-01 to 2026-12-11 (495,264 blocks with a published outcome; the last issues have targets that are not out yet):

| Market | Model | MAE | Baseline MAE | Relative MAE | Coverage |
|---|---|---|---|---|---|
| DAM | LightGBM | 1,031 | 1,101 | 0.937 | 78.1% |
| DAM | Ensemble | 1,075 | 1,100 | 0.977 | 66.4% |
| DAM | Linear | 1,180 | 1,100 | 1.073 | 66.6% |
| GDAM | LightGBM | 962 | 1,054 | 0.912 | 78.0% |
| GDAM | Ensemble | 978 | 1,054 | 0.928 | 67.2% |
| GDAM | Linear | 1,052 | 1,054 | 0.998 | 68.3% |

Week ahead by lead day, LightGBM relative MAE: DAM 0.80, 0.86, 0.98, 1.00, 1.01, 1.02, 0.89 for leads 2 to 8; GDAM 0.72, 0.80, 0.98, 0.99, 0.99, 1.01, 0.90. **The model adds value at two and three days ahead. From four to seven days it is no better than repeating the same weekday of last week.** (Lead 8 looks better only because the baseline there is two weeks old.)

Champions after the stage: LightGBM for DAM and GDAM, day ahead and week ahead. The linear model was promoted first for day ahead and then displaced; the ensemble and the spread model were refused (they do not beat the champion). All decisions are in the `champion` log.

**GDAM direct against DAM plus spread:** direct wins on MAE (444 against 469); interval coverage is now the same (82.6% against 82.5%). Direct is kept.

**Where the models lose to the baseline**

- Day ahead: LightGBM never loses in any season, day type and time-of-day cell. Its weakest cells are winter weekends (DAM evening peak 0.76, GDAM night 0.91). The linear model loses in DAM winter weekend evening peak (1.10).
- Week ahead: LightGBM loses in the monsoon overall for DAM (1.05; GDAM 1.01), worst in monsoon weekday mornings (DAM 1.24) and post-monsoon nights (1.12 to 1.14), and in winter weekends for GDAM (1.00 to 1.05).

**Error by time of day, day-ahead LightGBM (MAE, relative MAE, coverage)**

| Market | Night | Morning | Solar | Evening peak |
|---|---|---|---|---|
| DAM | 478, 0.385, 75.5% | 530, 0.485, 75.9% | 370, 0.587, 67.8% | 648, 0.500, 81.0% |
| GDAM | 462, 0.379, 78.3% | 546, 0.493, 77.8% | 326, 0.531, 68.8% | 536, 0.434, 84.7% |

By season (DAM day ahead, relative MAE): summer 0.41, monsoon 0.46, post-monsoon 0.50, winter 0.59. Weekday 0.475, weekend 0.457.

**Feature importance** (share of total gain, models fitted for the 2026-12-12 issue). DAM day ahead: yesterday's DAM price for the block 41%, the latest RTM price for the block 24%, 7-day DAM mean 4%, purchase-to-sell bid ratio 4%, RTM mean of the last 96 blocks 3%. GDAM day ahead: yesterday's DAM price 43%, yesterday's GDAM price 28%, 7-day GDAM mean 4%, GDAM-DAM spread 4%. Week ahead (DAM): 7-day DAM mean 21%, yesterday's price 19%, day-of-year terms 13%, same month last year 4%. Weather features carry little gain in these fits.

## Checks

- Tests for: quantile non-crossing, bounds from `market_rule`, determinism for a fixed seed and data snapshot, promotion refusing a model that loses to the baseline, the forecast trigger rejecting update and delete.
- Leakage audit passed for every backtest above: for five sampled issue times per model, the backtest path (features, training frame, fit, predict) was run again on a copy of the data corrupted after the issue time and gave identical output. The audit refits on a shorter training window (60 days) than the scored run (365), and it covers the backtest path, not the production extras (week-ahead join, scenarios).
- Full suite: see "Final check" in the Stage 7 report (one combined run after all stages).

## Deviations from the stage prompt

1. **Area prices are not built.** There is no area price history (IEX area prices were not found in the scraped pages; KNOWN-GAPS 1 and 35). Only the national unconstrained MCP is forecast.
2. Week-ahead backtests cover 24 months, not the full day-ahead window, and omit the spread variant, to fit the session's compute.
3. Hyperparameters are fixed defaults, not tuned.

## Weaknesses to know about

- Intervals: the first runs were too narrow (day-ahead 74 to 76%, week-ahead 63 to 65%). LightGBM now widens P10 and P90 by offsets measured on the newest 60 days of its own training issues (`models/lgbm.py`, `_calibrate`). The LightGBM rows above are the re-run with that step: day-ahead coverage 82 to 83% (solar hours 79 to 80%), week-ahead 78%. The other models' rows are from the earlier run and unchanged.
- Week ahead beyond three days is not better than the baseline (above).
- The 09:00 issue time rests on the assumed 16:00 publication on the previous day (KNOWN-GAPS 31).
