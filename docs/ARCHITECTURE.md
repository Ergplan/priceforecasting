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
