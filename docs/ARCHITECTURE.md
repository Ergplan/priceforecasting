# Architecture

State after Stage 1: IEX prices and clearing curves are fetched, stored raw, parsed and loaded into Postgres. No exogenous data, features or models.

## Components

| Module | Responsibility |
|---|---|
| `iexf.ingest.payload` | Pull the embedded JSON out of an IEX page |
| `iexf.ingest.iex` | Market snapshot: `Fetcher`, `snapshot_url`, `parse_snapshot`, `ingest_prices`, `rebuild_prices` |
| `iexf.ingest.iex_curves` | Aggregate demand and supply: `curve_url`, `parse_curve`, `ingest_curves` (request budget), `rebuild_curves` |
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
| `audit_log` | id | every load, revision and rebuild |

`area` is `ALL` for the national unconstrained MCP. No other area is loaded yet.

## Critical path (ingestion)

`cli._ingest` -> `iex.ingest_prices` -> `Fetcher.get` -> `raw.save` (bytes and hash first) -> `iex.parse_snapshot` -> `load.load_prices` (sets the writer flag for one transaction, upserts, audits).

## What changed in Stage 1

- Migration `001_init.sql`, the raw store, the single write path and its triggers.
- Price and curve scrapers with resumable, cached, polite fetching.
- Quality checks and the `quality`, `rebuild`, `migrate` commands.
- CI now starts a Postgres service.
