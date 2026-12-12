# Architecture

State after Stage 2: IEX prices, clearing curves and open weather data are stored with `available_at`; `features.build` assembles features for all four horizons. No demand or state data, no models.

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
| `iexf.store.raw` | Immutable raw files on disk plus the `raw_file` table |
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
- Tables `backtest_run`, `backtest_metric` (migration 004). Backtest forecasts are not written to the `forecast` table; that table is for issued forecasts (Stage 4).
- The seasonal-naive reference: day-ahead and week-ahead use the price of the same block on the most recent available same weekday; month-ahead and year-ahead use the same month last year scaled by the trailing year-on-year ratio, falling back to the 28-day day-type mean. P10 and P90 come from the baseline's own past errors by lead bucket and time-of-day group.
- `config/block_groups.yaml` (night, morning, solar, evening peak) and issue schedule fields in `config/horizons.yaml`.
- Features `{market}_naive_same_weekday` and `{market}_yoy_ratio` added to `features.build`.

## Critical path (forecast)

`cli.train` → `forecast.issue.train(conn, view, market, horizon, family, issue_time, model_dir)`: builds the features of the issues in the 365 days before the issue time with `features.build`, joins the outcomes public at that time (`harness.training_frame`), fits `forecast.issue.make_model(family, ...)`, stores the fitted model under `data/models/` and records it with `registry.register_version`.

`cli.forecast` → `forecast.issue.issue(conn, view, market, horizon, issue_time, model_dir)`: `features.build` → `registry.champion` → newest `model_version` of that family fitted at or before the issue time → `model.predict` → blocks the champion could not forecast are taken from the seasonal-naive version and flagged degraded → `harness.bound` (floor, cap, quantile order) → `INSERT` into `forecast` (append-only trigger).

`cli.promote` → `registry.promote`: compares the newest backtest of the family with the newest baseline backtest over the same issues and with the current champion; refuses a family that does not beat both.

## What changed in Stage 4

- `models/lgbm.py` (`LgbmQuantile`: one booster per quantile and lead-day group, plus a classifier for the probability of clearing at the cap; `LgbmSpread`: GDAM as DAM forecast plus spread), `models/linear.py` (`Lear`: lasso on asinh-transformed prices per time-of-day group), `models/ensemble.py` (quantile average), `models/common.py`.
- `registry/registry.py`, `forecast/issue.py`, `backtest/compare.py` (models side by side; by time of day, season, day type; losing regimes).
- Tables `model_version`, `champion` (promotion log; the champion is the newest row), `forecast` (append-only) in migration 005. `config/seasons.yaml`.
- `harness.run_many` builds features once per issue for all models and adds the cap in force to the feature rows.
- CLI: `iexf train`, `iexf forecast`, `iexf promote`, `iexf compare`.
- Area prices are not forecast: there is no area price data (KNOWN-GAPS 1).
