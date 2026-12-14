# Architecture

State after Stage 7 (built in one session; see the stage reports for what was verified): IEX prices, sampled clearing curves and open weather data are stored with `available_at`; `features.build` assembles features for all four horizons; four model families are backtested and the champion per market and horizon issues into the append-only `forecast` table; a daily job and a 15-day cycle run from one CLI; a read-only Next.js app shows the results. Not deployed: the database, raw files and web app run only on the build machine.

## Components

| Module | Responsibility |
|---|---|
| `iexf.ingest.payload` | Pull the embedded JSON out of an IEX page |
| `iexf.ingest.iex` | Market snapshot: `Fetcher`, `snapshot_url`, `parse_snapshot`, `ingest_prices`, `rebuild_prices` |
| `iexf.ingest.iex_curves` | Aggregate demand and supply: `curve_url`, `parse_curve`, `ingest_curves` (request budget), `rebuild_curves` |
| `iexf.ingest.weather` | Open-Meteo actuals and past forecasts: `actual_url`, `forecast_url`, `parse`, `ingest_weather` |
| `iexf.ingest.grid_monthly` | Grid-India monthly report PDF (file): `pdf_to_text`, `parse_supply_position`, `ingest_report` |
| `iexf.features.view` | `DataView.load`: in-memory copy of prices, weather aggregates, curves and caps, each row with `available_at` |
| `iexf.features.build` | `build(view, issue_time, horizon, market)`: the only feature path; `snapshot_id`, `save_snapshot` |
| `iexf.store.db` | Connection (autocommit) and migrations |
| `iexf.store.raw` | Immutable raw files plus the `raw_file` table: local directory, and the private Vercel Blob store (`raw/<path>`) when `BLOB_READ_WRITE_TOKEN` is set; SHA-256 checked on every read; `push_all` (`iexf raw-push`) |
| `iexf.store.publish` | `publish(src, dst)` (`iexf publish`): copies what the web app reads from the job database to `PUBLISH_DATABASE_URL`, new rows only, one transaction per table; non-base scenarios at P50 only; weather only the newest same-day rows |
| `iexf.store.load` | The only writer of `price_actual` and `clearing_curve`: `load_prices`, `load_curves`, `clear_parsed`, `seed_market_rule` |
| `iexf.monitor.quality` | `check_prices` (completeness, bounds, congestion count), `check_curves` (crossing step against MCP) |
| `iexf.monitor.watch` | Continuous checks |
| `iexf.cli` | `iexf migrate | ingest prices | ingest curves | quality | rebuild | watch` |

## Data model

| Table | Key | Written by |
|---|---|---|
| `raw_file` | id; unique (url, sha256) | `raw.save`; update and delete blocked by trigger |
| `market_rule` | (market, valid_from) | `load.seed_market_rule` from `config/market_rule.yaml` |
| `price_actual` | (market, area, delivery_date, block) | `load.load_prices` only; trigger rejects other writers |
| `clearing_curve` | (market, delivery_date, block, side, price_rs_mwh) | `load.load_curves` only; trigger rejects other writers |
| `weather` | (point, variable, lead_days, valid_time); lead 0 = actual | `load.load_weather` only; trigger rejects other writers |
| `state_month` | (state, month) | `load.load_state_month` only |
| `audit_log` | id | every load, revision and rebuild |

`area` is `ALL` for the national unconstrained MCP. No other area is loaded yet.

## Critical path (ingestion)

`cli._ingest` -> `iex.ingest_prices` -> `Fetcher.get` -> `raw.save` (bytes and hash first) -> `iex.parse_snapshot` -> `load.load_prices` (sets the writer flag for one transaction, upserts, audits).

## What changed in Stage 1

- Migration `001_init.sql`, the raw store, the single write path and its triggers.
- Price and curve scrapers with resumable, cached, polite fetching.
- Quality checks and the `quality`, `rebuild`, `migrate` commands.
- CI now starts a Postgres service.

## Critical path (features)

`cli._features` -> `DataView.load` -> `features.build`: filter prices, weather and curves to `available_at <= issue_time` (the only place data enters) -> `_targets` -> feature groups allowed for the horizon in `config/horizons.yaml` (`_calendar`, `_price_recent`, `_price_seasonal`, `_rtm_recent`, `_weather_forecast`, `_weather_normal`, `_curve`) -> `save_snapshot` (Parquet under `data/snapshots/`, named by content hash).

## What changed in Stage 2

- Migration `002_weather.sql`; Open-Meteo ingestion; `config/weather_points.yaml`, `config/horizons.yaml`.
- Feature store with leakage, perturbation and reproducibility tests for all four horizons and both markets.
- `iexf ingest weather`, `iexf features`, `iexf grid-report`, `iexf rebuild --only`.
- Migration `003_state_month.sql` and the Grid-India monthly report parser.

## Critical path (backtest)

`cli.backtest` → `features.DataView.load` → `backtest.harness.run_many(models, view, market, horizon, start, end)`: for each time from `harness.issue_times` (09:00 IST; daily for day-ahead and week-ahead, 1st and 16th for month-ahead and year-ahead) it calls `features.build`, refits the model on retrain days from `harness.training_frame` (only outcomes with `available_at <= issue`), calls `model.predict`, and passes the result through `harness.bound` (floor, cap from `market_rule`, quantiles uncrossed). `harness.audit_leakage` re-issues sampled forecasts on `harness.corrupt_after(view, issue)` and raises `LeakageError` on any difference. `backtest.report.write` scores with `backtest.metrics.score` and `metrics.level_and_shape`, writes Parquet forecasts under `data/backtests/`, a Markdown and HTML report under `docs/reports/backtests/`, and rows in `backtest_run` and `backtest_metric`.

## What changed in Stage 3

- New packages `backtest/` (harness, metrics, report) and `models/` (`baseline.SeasonalNaive`).
- Tables `backtest_run`, `backtest_metric` (migration 004; `backtest_run.skipped`, the scheduled issues with no forecast, from migration 008). Backtest forecasts are not written to the `forecast` table; that table is for issued forecasts (Stage 4).
- The seasonal-naive reference: day-ahead and week-ahead use the price of the same block on the most recent available same weekday; month-ahead and year-ahead use the same month last year scaled by the trailing year-on-year ratio, falling back to the 28-day day-type mean. P10 and P90 come from the baseline's own past errors by lead bucket and time-of-day group.
- `config/block_groups.yaml` (night, morning, solar, evening peak) and issue schedule fields in `config/horizons.yaml`.
- Features `{market}_naive_same_weekday` and `{market}_yoy_ratio` added to `features.build`.

## Critical path (forecast)

`cli.train` → `forecast.issue.train(conn, view, market, horizon, family, issue_time)`: builds the features of the issues in the 365 days before the issue time with `features.build`, joins the outcomes public at that time (`harness.training_frame`), fits `forecast.issue.make_model(family, ...)`, stores the fitted model in `model_artifact` (pickle bytes plus SHA-256) and records it with `registry.register_version`.

`cli.forecast` → `forecast.issue.issue(conn, view, market, horizon, issue_time)`: `features.build` → `registry.champion` → newest `model_version` of that family fitted at or before the issue time → `model.predict` → blocks the champion could not forecast are taken from the seasonal-naive version and flagged degraded → `harness.bound` (floor, cap, quantile order) → `INSERT` into `forecast` (append-only trigger).

`cli.promote` → `registry.promote`: compares the newest backtest of the family with the newest baseline backtest over the same issues and with the current champion; refuses a family that does not beat both.

## What changed in Stage 4

- `models/lgbm.py` (`LgbmQuantile`: one booster per quantile and lead-day group, plus a classifier for the probability of clearing at the cap; `LgbmSpread`: GDAM as DAM forecast plus spread), `models/linear.py` (`Lear`: lasso on asinh-transformed prices per time-of-day group), `models/ensemble.py` (quantile average), `models/common.py`.
- `registry/registry.py`, `forecast/issue.py`, `backtest/compare.py` (models side by side; by time of day, season, day type; losing regimes).
- Tables `model_version`, `champion` (promotion log; the champion is the newest row), `forecast` (append-only) in migration 005. `config/seasons.yaml`.
- `harness.run_many` builds features once per issue for all models and adds the cap in force to the feature rows.
- CLI: `iexf train`, `iexf forecast`, `iexf promote`, `iexf compare`.
- Area prices are not forecast: there is no area price data (KNOWN-GAPS 1).

## Critical path (long horizons and scenarios)

`forecast.issue.issue` for `month_ahead` and `year_ahead`: `features.build` (groups `calendar`, `price_seasonal`, `price_profile`, `weather_normal`) → champion model (`models.seasonal_curve.SeasonalCurve` when promoted, else the seasonal naive) → `issue.blend_with_week` (days 6 to 8 fade from the newest week-ahead issue into the curve) → `forecast.scenario.apply` for each case in `config/scenarios.yaml` using ratios from `forecast.scenario.effects` (which calls `models.reclear.clear_blocks` on the stored curves) → `harness.bound` → `INSERT` with the `scenario` column; the ratios are stored in `scenario_effect`.

## What changed in Stage 5

- `models/seasonal_curve.py`: level (last 28 days, de-seasonalised by the month index) times a seasonal shape (block profile by season and day type from the last 365 days, blended with the last 28 days); three parameters chosen by grid search on the training issues; quantiles from the model's own past ratio errors by lead month.
- `models/long_horizon.py`: two trained competitors for the same horizons, both on the price as a ratio to the trailing-year mean so that a change in level does not carry over. `LgbmLong` (`lgbm_long`): one LightGBM median model on calendar, lead and level-free seasonal inputs. `RidgeLong` (`ridge_long`): ridge regression of the departure from the seasonal norm on harmonics and the same ratios. `long_ensemble` is the quantile average of `seasonal_curve` and `lgbm_long` only; `ridge_long` is reported but not a member.
- Long-horizon bands (`models/common.py`, used by `seasonal_curve`, `lgbm_long` and `ridge_long`): `forward_blocks` replays past forecasts inside the training frame (fit on issues before a cut date whose delivery days had passed, score the issues after it, six cuts from 548 to 91 days back); `error_bands` takes P10 and P90 of those errors by lead month and time-of-day band, then widens them by what the band of the older half of the issues missed on the newer half. Nothing in it uses an outcome that was not public at the fit.
- `models/reclear.py`: re-clears a stored demand and supply curve after a horizontal shift; `forecast/scenario.py`: scenario effects by season, day type and time of day, state balance table, and `fit_balance_price` (refuses below 24 months of state data).
- Feature group `price_profile` in `features.build`; `config/scenarios.yaml`; migration 006 (`forecast.scenario`, table `scenario_effect`).
- Not built: a capacity-addition pipeline and a fitted state-balance-to-price relation (one month of state data; KNOWN-GAPS). Scenarios are fixed sensitivity shifts, labelled as such everywhere.

## Critical path (operations)

`cli daily` → `forecast.cycle.daily`: `_refresh` (ingest prices and weather; failures are recorded, not fatal) → for each scheduled issue of the last `CATCH_UP_DAYS` that is missing (`cycle.has_issue`): `cycle.ensure_models` (train if the newest version is older than `max_model_age_days`) → `issue.issue` at the scheduled time → `cycle.check_and_alert` (`monitor.status.all_checks`: `freshness`, `dead_man`, `drift`; `monitor.alert.raise_alert`) → `cycle.record` (`job_run`).

`cli cycle` → `forecast.cycle.cycle`: refresh → `cli.run_backtests` over `cycle_backtest_days` → `registry.promote` for each family (refusals are logged) → retrain → issue all four horizons → checks → `cycle.write_report` (`docs/reports/cycles/`).

## What changed in Stage 6

- `forecast/cycle.py`, `monitor/status.py`, `monitor/alert.py`, `store/backup.py`; migration 007 (`model_artifact`, `job_run`, `alert`); `config/monitor.yaml`, `config/holidays.yaml`.
- CLI: `iexf daily`, `iexf cycle`, `iexf status`, `iexf backup`.
- `.github/workflows/ingest.yml`, `daily-forecast.yml`, `cycle.yml`, `backup.yml`; `ops/jobs.yaml` and `ops/launchd/` (untested).

## Job runner

The scheduled jobs run on the Mac mini (user decision, 2026-12-14): `ops/launchd/*.plist`, installed by `ops/launchd/install.sh`, after `ops/mac-setup.sh` has set up PostgreSQL 16, the job database and `uv`. The jobs write the Mac mini's own database (`DATABASE_URL`, full history) and `iexf publish` copies what the site reads to Neon (`PUBLISH_DATABASE_URL`). `.github/workflows/` keeps `ci.yml` on every push; the four job workflows only run by hand, as a fallback.

Every command that writes or trains (`cli.LOCKED`) holds `store.db.job_lock`, a PostgreSQL advisory lock on the job database: a second job waits for the first, up to six hours. This replaces the GitHub concurrency group, so the 09:10 cycle on the 1st and 16th waits for the 09:00 daily issue. `iexf raw-check` verifies every recorded raw file on the machine against its SHA-256, for use after the raw directory is moved.

## Web app (Stage 7)

`web/` is a Next.js App Router project. `web/lib/db.ts` connects with `DATABASE_URL_READONLY` (role `iexf_web`, created by `ops/readonly-role.sql`: SELECT on the tables the pages need, read-only transactions). `web/lib/queries.ts` holds every SQL statement; `web/lib/shape.ts` holds pure display helpers with tests. The app never computes a forecast.

| Route | Shows |
|---|---|
| `/` | Day-ahead DAM and GDAM, 96 blocks with the P10 to P90 range, against the outcome or the latest published day |
| `/week` | Week-ahead by block and by day |
| `/long` | Month-ahead and year-ahead: daily (month ahead) or monthly curve; for month ahead every 15-minute block of the issue and a day picker (`?day=`) with that day's 96 blocks; scenarios, month by hour table, scenario derivation, state balance |
| `/accuracy` | Backtest results per model with the baseline beside them, champion by time of day, issued forecasts against outcomes, champion log |
| `/health`, `/cycle/[id]` | Data freshness, latest issues, job runs, alerts; a cycle report as HTML |
| `/api/forecast`, `/api/issues`, `/api/actuals`, `/api/accuracy`, `/api/registry`, `/api/health` | Read-only JSON |
| `/api/export` | One CSV or Excel file per issue |

Additional tables in the data model: `backtest_run`, `backtest_metric`, `model_version`, `model_artifact`, `champion`, `forecast`, `scenario_effect`, `job_run`, `alert` (see the migrations; `forecast`, `champion`, `model_version`, `model_artifact`, `scenario_effect` reject update and delete by trigger).

## Schedule

| Job | IST | Command |
|---|---|---|
| Ingest | several times a day | `iexf ingest prices`, `iexf ingest weather` |
| Daily forecast | 09:02 | `iexf daily` |
| Cycle | 1st and 16th | `iexf cycle` |
| Backup | weekly | `iexf backup` |
