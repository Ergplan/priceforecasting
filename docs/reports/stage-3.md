# Stage 3 report: backtest harness and baselines

Date: 2026-12-12. Tag at start: `stage-3-start`.

## What was built

- `backtest/harness.py`: rolling-origin backtest. It issues at 09:00 IST exactly as production will (daily for day-ahead and week-ahead; on the 1st and 16th for month-ahead and year-ahead), builds features through `features.build`, refits on the 1st and 16th using only outcomes already public at that moment, and bounds every forecast by the floor and cap in `market_rule`.
- `backtest/metrics.py`: MAE, RMSE, sMAPE, relative MAE against the seasonal naive, pinball loss at P10/P50/P90, P10 to P90 coverage, hit rate for blocks at the cap; by lead day and by time-of-day group (night, morning, solar, evening peak). For long horizons: error on the monthly average price and on the daily shape, separately.
- `models/baseline.py`: the seasonal-naive baseline. Day-ahead and week-ahead: same block on the most recent available same weekday. Month-ahead and year-ahead: same month last year scaled by the trailing year-on-year change. P10 and P90 from its own past errors.
- `backtest/report.py`: a Markdown and HTML report per run under `docs/reports/backtests/`, forecasts as Parquet, metrics in the database.
- Leakage audit: sampled forecasts are re-issued with every later observation altered; any change in the forecast fails the run.

## Baseline results (all out of sample, Rs/MWh)

| Market | Horizon | Issues | Scored blocks | MAE | RMSE | P10 to P90 coverage | Cap hit rate |
|---|---|---|---|---|---|---|---|
| DAM | day-ahead | 2024-01-01 to 2026-12-11 (1,076) | 103,296 | 1,031 | 1,889 | 80.3% | 74.7% |
| DAM | week-ahead | same (1,076) | 720,384 | 1,057 | 1,922 | 80.2% | 74.2% |
| DAM | month-ahead | 2024-01-01 to 2026-12-01 (71) | 202,272 | 1,480 | 2,177 | 78.7% | 60.2% |
| DAM | year-ahead | same (71) | 2,075,904 | 1,572 | 2,331 | 69.0% | 44.7% |
| GDAM | day-ahead | 2022-04-15 to 2026-12-11 (1,702) | 163,392 | 1,175 | 2,042 | 81.2% | 76.7% |
| GDAM | week-ahead | same (1,702) | 1,141,056 | 1,204 | 2,075 | 81.1% | 76.0% |
| GDAM | month-ahead | 2022-05-01 to 2026-12-01 (111) | 317,472 | 1,604 | 2,250 | 79.4% | 65.1% |
| GDAM | year-ahead | same (111) | 3,477,504 | 1,714 | 2,400 | 71.9% | 54.3% |

These are the numbers every later model has to beat. Relative MAE of the baseline against itself is 1.000 by construction.

Monthly average price error of the long-horizon baseline: DAM about Rs 920 to 1,150 (19% to 23%) depending on lead month; GDAM about Rs 1,010 to 1,260 (18% to 24%). Shape error (block ratio to the monthly mean) 0.14 to 0.21.

Where the baseline is weakest: the evening peak (DAM day-ahead MAE 1,297 against 631 in solar hours) and the night blocks; about 18% of scored blocks cleared at the cap.

## Checks

- Tests: 86 pass (metrics against hand-computed cases; a synthetic weekly series on which the baseline scores zero error; a deliberately leaky feature pipeline is caught by the audit and raises `LeakageError`).
- Leakage audit passed on 5 sampled issues for each of the 8 runs.
- Definition of done, Stage 3: reports exist for both markets and all four horizons; DAM covers 35 months, GDAM all history from April 2022; leaky model caught; metric tests pass.

## Found and fixed during the stage

- A real-time-market day with missing blocks (17 July 2024, 94 blocks) made one feature return two rows for two blocks. Fixed, with a test.
- The level-and-shape score required whole calendar months, which a 30-day horizon never covers. It now scores months at least 90% covered.

## Deviations from the stage prompt

- Backtest forecasts are stored as Parquet files, not in a `backtest_forecast` table (the year-ahead runs alone are 6 million rows). Metrics and run records are in the database.
- The month-ahead and year-ahead baselines are refitted at every issue (issues are already only on the 1st and 16th).

## Independent review

Same-family reviewer in a fresh context (no second-family model key is available; KNOWN-GAPS 17). Findings and resolutions are listed below.

Fixed in code:
- No direct test of the two new features, of non-zero shape error, of by-lead and by-group scores, or of the audit's data corruption: tests added (86 tests now).
- The audit could pass on an empty forecast, and did not alter curve prices: it now fails on an empty forecast and alters every table.
- An issue skipped for lack of history was only logged: skipped issues in the scored window are now counted and printed in each report, with whether the audit ran.
- A window with no scheduled issue, or an empty result, crashed obscurely: now a clear error.
- A rerun after a code change replaced the earlier run's database rows: the run id now includes the code commit, training window and a digest of the forecasts.

Not resolved by code (do not block the stage):
- Retraining "every 15 days" is implemented as the 1st and 16th of each month (gaps of 13 to 16 days), so cycle dates are predictable.
- The audit samples 5 issues per run with a 60-day training window, and trusts `available_at`; a wrong publication-time assumption is invisible to it (KNOWN-GAPS 31, 33).
- Month-ahead level error is scored only for issues on the 1st (issues on the 16th cover half of two months).
- Blocks where the naive reference is missing are not forecast by the baseline; relative MAE is always computed on matched rows.
- The baseline uses last year's price unscaled until two full years of history exist; this is part of its definition.
- The eight committed reports were generated just before these fixes; the fixes do not change any score. They will be regenerated with the Stage 4 runs.

## Open items for the user

1. Grid-India monthly reports for the other months: the laptop's Downloads folder cannot be reached from this cloud session; please attach the PDFs in the chat.
2. Bulk clearing-curve backfill (about 270,000 requests to IEX): on hold until confirmed.
3. No source found for area prices; a source or file is needed before area forecasts can be built.
4. Publication time of DAM results (assumed 16:00 IST the day before) is unconfirmed.
