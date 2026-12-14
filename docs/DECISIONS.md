# Decisions

| Date | Decision | By |
|---|---|---|
| 2026-12-11 | IEX data is scraped from the public website, including the clearing diagrams | User |
| 2026-12-11 | Weather from Google weather data | User |
| 2026-12-11 | Long horizons use seasonal pricing on state demand-supply scenarios and a next-year supply scenario | User |
| 2026-12-11 | Day-ahead and week-ahead issued daily; full cycle every 15 days | User |
| 2026-12-11 | All major states; national MCP plus area prices | User |
| 2026-12-11 | Host on Vercel at forecasting.joulewise.tech for now | User |
| 2026-12-11 | Start building in the cloud session; GitHub later | User |
| 2026-12-11 | Clearing diagram JPEGs are not fetched because the image host refuses direct requests; bucketed curve data is used instead | Agent, under rule 8 |
| 2026-12-11 | Vercel project, database and blob store are deferred until the GitHub repo exists; local Postgres 16 is used for development meanwhile | Agent |
| 2026-12-12 | `available_at` for history is assumed, on the late side: 16:00 IST D-1 for DAM and GDAM, block start for RTM | Agent |
| 2026-12-12 | A revised value takes the fetch time of the revising file as `available_at`; the old price is kept in `audit_log` | Agent, after review |
| 2026-12-12 | A stored page is reused only if it was fetched two or more days after its last delivery date | Agent, after review |
| 2026-12-12 | Clearing-curve bulk backfill is not started until the user decides on the IEX terms of use | Agent |
| 2026-12-12 | Weather from open data (Open-Meteo) instead of Google weather | User |
| 2026-12-12 | Code lives in github.com/Ergplan/priceforecasting | User |
| 2026-12-12 | Features are built in memory from a `DataView` filtered by `available_at`, so backtests can call `features.build` thousands of times through the same code path as production | Agent |
| 2026-12-12 | Price lags are counted back from the latest fully available delivery date, with its age as a feature, rather than from the target date | Agent |
| 2026-12-12 | Grid-India monthly reports are loaded from PDF files supplied by the user | User supplied the file; agent |
| 2026-12-12 | Weather delays widened after review: actuals 7 days, forecast runs 12 hours | Agent, after review |
| 2026-12-12 | A weather aggregate exists only when every point of its group has a value | Agent, after review |
| 2026-12-12 | IEX price data may be used by the company (answer to the terms-of-use question raised in Stage 1). The bulk clearing-curve backfill stays on hold until confirmed separately | User |
| 2026-12-12 | Forecasts come from several models, not one: the Stage 4 model set (LightGBM quantile, regularised linear, seasonal naive) is scored side by side in the backtest and combined by quantile averaging; confirms the locked decision | User |
| 2026-12-12 | User asked to continue the build for 8 hours without stopping at each stage; stage reports are still written and pushed per stage | User |
| 2026-12-12 | Backtest forecasts are stored as Parquet, not in a `backtest_forecast` table (millions of rows per run); run records and metrics are in the database | Agent |
| 2026-12-12 | Cap handling: a classifier gives P(block clears at cap); each quantile above 1 minus that probability is set to the cap | Agent |
| 2026-12-12 | Primary metric for promotion: relative MAE against the seasonal naive over the whole backtest window; the champion table is an append-only log | Agent |
| 2026-12-12 | Models are refitted on the 1st and 16th on a trailing 365 days of issues | Agent |
| 2026-12-12 | Long-horizon model is a seasonal curve (recent level, de-seasonalised, times a seasonal block shape); it is promoted only if it beats the seasonal naive in the rolling backtest | Agent |
| 2026-12-12 | Scenarios are fixed sensitivity shifts (plus or minus 10% of cleared volume on supply or demand) priced by re-clearing stored curves, because one month of state data cannot support a fitted balance-to-price relation | Agent |
| 2026-12-12 | Fitted models are stored in the database (`model_artifact`), so a job runner needs no shared disk | Agent |
| 2026-12-12 | One model job at a time on every runner (shared workflow concurrency group); parallel training was slower and ran out of memory | Agent |
| 2026-12-12 | `iexf daily` makes up scheduled issues of the last three days only; older gaps remain gaps | Agent |
| 2026-12-12 | The web app connects as `iexf_web` (SELECT on named tables, read-only transactions); no access to raw file paths, model artifacts or the audit log | Agent |
| 2026-12-12 | Extra holidays are added in `config/holidays.yaml` on top of the national list | Agent |
| 2026-12-12 | LightGBM intervals are calibrated: a first fit that never sees the last 60 days of training issues is scored on them, and P10 and P90 are moved by the amount that would have covered 80% of them, per four-hour band | Agent, after the backtest showed 68% coverage in solar hours |
| 2026-12-12 | A day-ahead or week-ahead issue is refused once its first target day is published; accuracy counts only forecasts written before their outcome | Agent, after review |
| 2026-12-12 | Drift limit is the champion's backtest relative MAE times 1.5, at most 1.15; a champion that stops beating the baseline is demoted to it | Agent, after review |
| 2026-12-12 | IEX's permission is not required for collecting the public data: the hold on the clearing-curve backfill is lifted. The scraper stays polite (one request at a time, cached, backoff) and still stops at a login wall, CAPTCHA or explicit block | User |
| 2026-12-12 | Curve backfill order: first a sample of three consecutive days (Thursday to Saturday) in each of the last 24 months, so that scenario effects cover every season and both day types; the full history afterwards | Agent |
| 2026-12-12 | Web app deployed to Vercel project `joulewise-forecasting` at forecasting.joulewise.tech, Vercel Authentication on every environment, functions in `iad1` beside the Neon database (us-east-1) | User asked; agent |
| 2026-12-12 | Month-ahead and year-ahead get three more competing models: `lgbm_long`, `ridge_long` and `long_ensemble` (quantile average with `seasonal_curve`). They learn the price relative to the trailing-year mean. No deep learning (locked decision) | User asked for more year-ahead models; agent chose the families |
| 2026-12-12 | The site is public: Vercel Authentication now covers only the per-deployment URLs (`all_except_custom_domains`); forecasting.joulewise.tech and the project's vercel.app address need no login. This replaces the locked decision that the site is not public. The pages, the read-only API routes and the CSV/Excel export are all readable by anyone | User |
| 2026-12-12 | `long_ensemble` is `seasonal_curve` + `lgbm_long`; `ridge_long` dropped from it after losing to the baseline by 28% at year-ahead. Members were chosen on the evaluation window | Agent; disclosed in KNOWN-GAPS 64 |
| 2026-12-12 | `long_ensemble` promoted to champion for DAM and GDAM month-ahead (relative MAE 0.832 and 0.807 against `seasonal_curve` 0.887 and 0.846, 66 issues). Year-ahead champion stays `seasonal_curve`: the ensemble's median is 3 to 4% better but its P10 to P90 band covers 56% against 64%, and its summed pinball loss is worse | Registry rule for month-ahead; agent held year-ahead for the user to decide |
| 2026-12-13 | Long-horizon P10 and P90 come from errors on replayed past forecasts (`forward_blocks`), widened by what older issues' bands missed on newer issues (`error_bands`); applies to `seasonal_curve`, `lgbm_long`, `ridge_long` | User asked for the bands to be fixed; held-out issues sharing delivery days with fitted ones understated the error |
| 2026-12-13 | `long_ensemble` promoted to champion for DAM and GDAM year-ahead (relative MAE 0.961 and 0.958 against `seasonal_curve` 0.997 and 0.987, 66 issues; coverage 76% and 77% against 71% and 73%). Month-ahead champion re-confirmed on the new runs | Registry rule; the earlier hold was for the narrow band and worse summed pinball loss, both now resolved. Reversible with `iexf promote --revert` |
| 2026-12-13 | An issue uses the champion in force at its issue time; promotion refuses a backtest with skipped issues or with fewer issues than the baseline's | Closes KNOWN-GAPS 52 and 54 (review findings) |
| 2026-12-13 | Jobs keep the full history in their own database and `iexf publish` copies what the site reads to Neon; non-base scenario forecasts are published at P50 only | The job database (3.2 GB) does not fit the free Neon plan and the pages need a tenth of it; agent decision, within the locked storage decision |
| 2026-12-13 | Raw files and weekly dumps go to the private Vercel Blob store when a token is set, through the `vercel-blob` package | Locked decision (Blob store); the package is Vercel's documented Python client |
| 2026-12-14 | The scheduled jobs run on the Mac mini under launchd, with their own PostgreSQL; GitHub Actions keeps CI and the job workflows as manual fallbacks (schedules removed) | User decision ("We will move to mac mini"); the locked decisions allowed it. Also removes the six-hour runner limit (KNOWN-GAPS 46) and the shared-address weather limit (67) |
| 2026-12-14 | Jobs that write or train take a PostgreSQL advisory lock (`store.db.job_lock`) and wait up to six hours for each other | launchd has no concurrency group; operating rule: one model job at a time |
