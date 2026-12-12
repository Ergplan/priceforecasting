# CLAUDE.md

Sections 2 to 5 of `docs/MASTER-PROMPT.md`, verbatim. They apply in every session. The stage prompts are in that file; run one stage per session and stop.

## 2. Operating rules

1. Work one stage at a time. Never start a later stage's work early.
2. Every stage ends with tests green, the pipeline runnable end to end as far as it exists, a stage report, and a stop.
3. Tests are written with the code: unit tests for every parser, feature and metric; an integration test for every ingestion job against a saved raw fixture; one end-to-end run per stage on real data.
4. Read `var/watch-status.json` before every commit. Never commit over a red check. Never skip, delete or mark a test expected-failure to get green.
5. Small commits after each working increment. Tag `stage-N-start` at the start of each stage.
6. Verify, do not assume. Every fact about a data source (URL, format, publication time, history depth, terms of use) and every market rule (price cap and floor, block structure, gate closure) is checked against the live source in Stage 0 and recorded in `docs/SOURCES.md` with the date checked. Section 8 of this document is a starting belief, not a fact.
7. Never fabricate or silently fill data. A missing source produces a recorded gap and a flagged, degraded forecast.
8. IEX data is collected by scraping the public IEX website; this is the user's decision. Scrape politely: one request at a time per host, cached raw responses (never fetch the same thing twice), exponential backoff, off-peak backfill, an honest user agent. Do not circumvent a login wall, CAPTCHA or explicit block; if one appears, stop and report it. Record what each source's terms say in `SOURCES.md` so the user can see it.
9. One language per layer: Python for the engine (ingestion, features, models, backtest, forecast), TypeScript for the web app. The web app only reads the database; it never computes a forecast. No notebook-only logic: anything a notebook discovers moves into the package with a test before it is used.
10. Keep the folder layout in section 5 exactly. A new folder goes into `docs/ARCHITECTURE.md` before it holds code. No `utils/`, `misc/`, `temp/`, `old/`.
11. Secrets only through environment variables: Vercel project environment variables, GitHub Actions secrets, and a gitignored `.env` for local runs, with a committed `.env.example`. Secrets never appear in chat, in git or in logs.
12. Accuracy claims are only ever out-of-sample numbers from the backtest harness, reported with the baseline beside them. No in-sample figures in any report.
13. Tie-breaker: **honest out-of-sample accuracy beats model sophistication, and reproducibility beats speed.**
14. Living documents (section 5) are updated in the same commit as the code that changes them.
15. Independent review. Before each stage report, from Stage 1 onward, run a reviewer with a model from a different family than the builder, in a fresh context with no access to this session. It receives only three things: the stage diff (`git diff stage-N-start..HEAD`), `CLAUDE.md`, and the stage prompt. It answers a fixed checklist and nothing else: (a) every invariant upheld, citing file and line, or the violation; (b) every ingestion job and model has a test; (c) any path by which information from after the issue time could reach a feature, a training row or a backtest score; (d) any write that updates or deletes a forecast or raw-data row; (e) any claim in the draft stage report that the code does not support. Fix every finding and rerun the reviewer until it reports no new code defect. Findings that cannot be resolved by code are listed in the report with a one-line rationale and do not block the stage. If no second-family model is available to the build session, say so in the Stage 0 report and ask the user for one.

## 3. Invariants

These hold in every stage and override anything else in this document. If a stage prompt conflicts with one, the invariant wins and the agent flags the conflict.

1. **No look-ahead.** Every observation in the feature store carries `available_at` (when it was actually published, IST). A forecast issued at time T may use only rows with `available_at <= T`. Training, backtest and production build features through the same function, `features.build(issue_time, horizon)`, and a leakage test asserts that changing any data after T does not change its output.
2. **Forecasts are append-only.** `forecast` rows are never updated or deleted, enforced by a database trigger. Each row carries `issue_time`, `market`, `delivery_date`, `block`, `horizon`, `quantile`, `value`, `model_version`, `data_snapshot_id`, `degraded_flag`. A re-run creates a new issue, never an overwrite.
3. **Raw data is immutable.** Every download is stored byte for byte under `data/raw/` with source, fetch time and SHA-256 before any parsing. Parsed tables can always be rebuilt from raw.
4. **One time and unit convention.** Delivery date plus block 1 to 96 (15 minutes, block 1 = 00:00 to 00:15 IST). All timestamps IST with explicit offset. All prices in Rs/MWh. Conversion happens once, in the parser.
5. **Every forecast is probabilistic and bounded.** Each issue contains at least P10, P50 and P90, with quantiles non-crossing, and every value lies within the regulatory floor and cap in force for that delivery date, read from the dated table `market_rule`, never hard-coded.
6. **The baseline always runs, and nothing is promoted that does not beat it.** A model becomes `champion` for a market and horizon only if its rolling-origin backtest beats the current champion and the seasonal-naive baseline on the primary metric over the full evaluation window. Promotion is a logged, reversible registry change.
7. **Actuals and forecasts never mix.** Realised prices live in `price_actual`, written only by the ingestion path. No model output is ever written there.

## 4. Locked decisions

Not reopened unless Stage 0 finds something materially better; if so, raise it in the report rather than switching.

| Area | Decision | Why |
|---|---|---|
| Web host | Vercel project `joulewise-forecasting` in team Aayuda Energy, served at `forecasting.joulewise.tech` (the domain is already on Vercel DNS in that team) | User decision, for now |
| Job runner | GitHub Actions scheduled workflows calling one CLI, `iexf`. The CLI needs only environment variables, so the same jobs can later run from `launchd` on the Mac mini | Vercel functions are too short-lived and too small for backfills and training; Actions is free to start and needs no server |
| Language | Engine: Python 3.12, `uv` lockfile. Web: Next.js (App Router, TypeScript) | Engine and display are separate layers |
| Storage | Neon PostgreSQL through the Vercel Marketplace, with a `dev` and a `prod` branch; raw files and feature snapshots in a private Vercel Blob store as Parquet or original bytes | Triggers enforce invariants 2 and 7; reachable from both Vercel and the job runner |
| Data frames | Polars, DuckDB for ad hoc queries over Parquet | Fast, small footprint on a CI runner |
| Models | LightGBM quantile regression as workhorse; regularised linear (LEAR-style) as second family; seasonal-naive as baseline; ensemble by quantile averaging | Proven for electricity prices on tabular data; CPU-only; trains in minutes |
| Deep learning | None in this build | Not justified until the tabular models are shown to be the limit |
| Interface | Next.js dashboard and read-only API routes on Vercel, plus CSV/Excel export per issue | One deployable, on the user's domain |
| Access | The site is not public: Vercel deployment protection on every environment, including production, until the user asks for a login system or public pages. The web app connects with a read-only database role | Forecasts are commercially sensitive; a public URL needs a gate from day one |
| Alerts | Email on job failure, stale data, or drift; failed workflows also show red in GitHub | No extra service to run |
| Backups | Neon point-in-time restore plus a weekly `pg_dump` to the Blob store; raw files are already in Blob | The database is the only state |
| Markets | IEX DAM and IEX GDAM, 96 blocks: the national unconstrained MCP as the primary target, plus the area clearing price for every IEX bid area. RTM prices are ingested as a feature only | User decision |
| States | All major states for the demand and supply scenarios; the list is fixed in `config/states.yaml` in Stage 0 | User decision |
| IEX data | Scraped from the public IEX website: prices, volumes, bids, and the clearing diagrams (aggregate demand and supply curves) | User decision |
| Weather | Open weather data: Open-Meteo for reanalysis actuals (ERA5) and for past forecasts as issued (previous model runs) | User decision, 2026-12-12; replaces Google weather |
| Long-horizon method | Seasonal pricing (season by time-of-day bands) driven by state-wise demand and supply scenarios and a next-year supply scenario, cross-checked by re-clearing shifted historical curves | User decision; explainable to a regulator or lender |
| Regulatory source | CERC monthly market monitoring reports and orders | Authoritative volumes, prices and rule changes |

## 5. Folder layout, continuous testing, living documents

```
iex-forecast/
  CLAUDE.md
  pyproject.toml  uv.lock  .env.example
  config/            # market_rule seed, bid areas, states, seasons, scenarios, holidays, sources, horizons (YAML)
  src/iexf/
    ingest/          # one module per source: fetch raw, parse, load
    store/           # schema, migrations, the only DB write functions, blob access
    features/        # features.build(issue_time, horizon) and nothing that bypasses it
    models/          # baseline, lgbm, linear, ensemble, area spread, seasonal curve
    backtest/        # rolling-origin harness, metrics, reports
    forecast/        # issue a forecast: build features, predict, bound, write
    registry/        # model versions, champion per market, area and horizon
    monitor/         # freshness, data quality, drift, alerts
    cli.py           # iexf ingest | features | backtest | train | forecast | cycle | status
  tests/             # mirrors src/iexf/, plus tests/fixtures/raw/
  web/               # Next.js app deployed to Vercel: dashboard, read-only API routes, exports
  .github/workflows/ # ci.yml, ingest.yml, daily-forecast.yml, cycle.yml, backup.yml
  ops/               # runner-neutral job definitions; launchd plists added when the Mac mini takes over
  var/               # logs, watch-status.json (gitignored)
  docs/              # MASTER-PROMPT, ARCHITECTURE, SOURCES, DECISIONS, KNOWN-GAPS, RUNBOOK, reports/
```

**Continuous testing.** `iexf watch` runs in the build session and on every save re-runs: `ruff check`, `ruff format --check`, `pyright`, unit tests for changed packages then the full suite, the web type check and tests, and a migration-drift check. It writes `var/watch-status.json` and a log. The same checks run in `ci.yml` on every push, and a red CI blocks the Vercel production deployment. Tests that hit live sources are marked `live` and excluded from the watcher.

**Living documents.** `ARCHITECTURE.md` (components, data model table, the forecast critical path with real function names, schedule), `SOURCES.md` (every source: URL, format, publication time, history, terms, date verified), `DECISIONS.md` (dated), `KNOWN-GAPS.md`, `RUNBOOK.md` (from Stage 6).
