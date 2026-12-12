# MASTER PROMPT: IEX DAM + GDAM price forecasting engine

Draft v0.3, 2026-12-11. Hosting for now: Vercel at `forecasting.joulewise.tech` (team Aayuda Energy), with scheduled jobs on GitHub Actions. The job runner is designed to move to a Mac mini later without code changes.

## 1. How to use this document

1. Put this file in the GitHub repo at `docs/MASTER-PROMPT.md`. It is pasted nowhere else.
2. Start Claude Code on that repo (a cloud session, or the Mac mini) and type: `Run Stage 0 of docs/MASTER-PROMPT.md`.
3. Each stage is one session. The agent works, runs the checks in section 9, writes `docs/reports/stage-N.md`, and STOPS. You read the report, answer its open questions in one numbered message, then type the next stage line.
4. In Stage 0 the agent copies sections 2 to 5 verbatim into `CLAUDE.md` so they are in context in every later session.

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

## 6. Plan

Horizons and cadence (confirmed by the user: day-ahead and week-ahead daily, everything re-issued on a 15-day rolling cycle):

| Horizon | Covers | Resolution | Issued |
|---|---|---|---|
| Day ahead | D+1 | 96 blocks | Daily, before the DAM bid window opens |
| Week ahead | D+2 to D+8 | 96 blocks | Daily |
| Month ahead | Next 30 days, rolling | 96 blocks as level times shape | 1st and 16th of each month |
| Year ahead | Next 12 months, rolling | Monthly level times a 96-block shape per month and day type, with scenarios | 1st and 16th of each month |

On the 1st and 16th the full **cycle** runs: refresh data, retrain every model on a window rolled forward 15 days, re-run the backtest, apply the promotion rule, issue all four horizons for both markets, and publish a cycle report.

| Stage | Content | Permanent things decided |
|---|---|---|
| 0 | GitHub repo, Vercel project and domain, database and blob store, source reconnaissance | Data sources, market rules, hosting |
| 1 | Price and clearing-curve scraping, history backfill | Schema, time convention, raw store |
| 2 | Exogenous data and the feature store | `available_at` discipline |
| 3 | Backtest harness, metrics, baselines | How accuracy is measured |
| 4 | Day-ahead and week-ahead models, DAM then GDAM | Model registry, promotion |
| 5 | Month-ahead and year-ahead: seasonal pricing on state demand-supply and next-year supply scenarios | Scenario structure |
| 6 | Scheduled workflows, 15-day cycle, monitoring, backups | Operations |
| 7 | Dashboard and API at forecasting.joulewise.tech, exports, runbook | Interface |

## 7. Stage prompts

### Stage 0: hosting, skeleton, reconnaissance

```
Set up hosting and verify the world. Write no ingestion or model code.

1. Hosting, asking the user before each step that creates something
   billable or public:
   - GitHub repository (private) under the user's account or organisation.
   - Vercel project joulewise-forecasting in team Aayuda Energy, connected
     to the repo with web/ as the root directory; add the domain
     forecasting.joulewise.tech; turn on deployment protection for
     production and preview. Deploy a placeholder page and confirm that an
     unauthenticated request to the domain is refused.
   - Neon Postgres through the Vercel Marketplace with dev and prod
     branches, a read-write role for the job runner and a read-only role
     for the web app; a private Blob store.
   - Environment variables in Vercel and secrets in GitHub Actions, named
     in .env.example.
2. Repo: the section 5 layout, pyproject with ruff, pyright, pytest,
   CLAUDE.md containing sections 2 to 5 of this file verbatim, ci.yml,
   iexf watch running in the build session.
   Runner check: from a GitHub Actions run, fetch one IEX page and one
   clearing diagram. If IEX refuses or throttles the runner's network,
   report it; the fallback is to run the same workflows on the Mac mini
   (as a self-hosted runner or under launchd), and nothing else changes.
3. Reconnaissance, recorded in docs/SOURCES.md, for every candidate in section 8:
   fetch one real sample, record URL, format, fields, units, publication time,
   how far back history goes, and what the terms of use say about automated
   collection. Save each sample as a test fixture.
   For the IEX clearing diagrams specifically: find out whether the points
   behind the chart are retrievable as data (the request the page itself
   makes) or only as an image; for which markets, blocks and dates they
   exist; and how far back. If only images exist, measure digitisation
   error on ten charts against the published MCP and MCV and report it.
   For Google weather: ask the user which product and credentials they
   hold, then establish variables, resolution, forecast lead, whether past
   forecasts as issued can be retrieved, and quota or cost per call.
   For CERC: locate the monthly market monitoring reports and list which
   tables are worth parsing.
4. Market rules: establish from CERC and IEX documents the price floor and cap
   for DAM and GDAM and every date they changed; the bid window, result
   publication time, and block structure; the current status of market coupling;
   the list of IEX bid areas with the states in each, and where area prices
   are published. Seed config/market_rule.yaml, config/bid_areas.yaml and
   config/states.yaml (all major states) with sources cited.
5. Check whether a second-model-family reviewer is available to this session.
6. Report: what exists, what could not be verified, licensed-data alternatives
   where scraping is not permitted, and the open questions in section 10 with
   your recommendation on each.

Done when section 9 Stage 0 checks pass. STOP.
```

### Stage 1: price ingestion and backfill

```
Build the price data foundation by scraping IEX. No exogenous data, no
features, no models.

Tables: raw_file(id, source, url, fetched_at, sha256, path);
market_rule(market, valid_from, valid_to, floor, cap, source);
price_actual(market, area, delivery_date, block, price_rs_mwh, cleared_mw,
purchase_bid_mw, sell_bid_mw, available_at, raw_file_id), primary key
(market, area, delivery_date, block), where area = 'ALL' is the national
unconstrained MCP and every other value is a bid area from
config/bid_areas.yaml carrying its area clearing price; written only by
store.load_prices; audit_log. The forecast table carries the same area
column. Raw files go to the Blob store, with raw_file.path as the blob key.
Markets: DAM, GDAM, RTM (RTM as feature input only). GDAM solar, non-solar and
hydro components stored where published.

Clearing curves: clearing_curve(market, delivery_date, block, side
[demand|supply], price_rs_mwh, cumulative_mw, method [data|digitised],
available_at, raw_file_id). The raw chart payload or image is kept under
data/raw/ like everything else. A consistency check asserts that the
intersection of the stored curves reproduces the published MCP and MCV
within a stated tolerance; blocks that fail are flagged, not dropped.

Modules: ingest.iex (fetch, parse, load, idempotent, resumable backfill);
ingest.iex_curves (same, for the clearing diagrams, with a request budget
per day so the backfill runs over nights rather than hammering the site);
store (migrations, single write path); monitor.quality (96 blocks per day,
no duplicates, values within market_rule bounds, gaps listed not filled,
and per block whether each area price equals the MCP or has split from it).

Backfill full available history for each market. Record realised
available_at where the source shows it, otherwise the documented publication
time, and say which in SOURCES.md.

Tests: parser against saved fixtures including a malformed file; idempotent
reload; a day with missing blocks is reported as a gap; trigger rejects a
write to price_actual from outside store.load_prices.

Done when section 9 Stage 1 checks pass. STOP.
```

### Stage 2: exogenous data and feature store

```
Add drivers and the single feature path. No models.

Ingest (each its own module, raw-first, with available_at): all-India,
regional and state-wise demand, energy met, peak met and shortage;
state-wise generation by fuel and renewable generation; weather actuals
and forecasts from open weather data (Open-Meteo) for a fixed list of points weighted
by state load and by solar and wind capacity (temperature, humidity,
irradiance or cloud, wind speed, rainfall); calendar (weekday, national
and state holidays, festivals, monsoon flags); slow fundamentals for the
long horizons (state-wise installed capacity by fuel, capacity under
construction with expected commissioning dates, coal stock days, reservoir
levels, fuel price indices); CERC monthly market monitoring report tables
(exchange volumes, prices, buyer and seller state participation).
Only sources that passed Stage 0.

Tables include state_balance(state, date, block or day as published,
demand_mw, met_mw, shortage_mw, own_generation_mw by fuel, available_at)
and capacity_pipeline(state, fuel, project, mw, expected_cod, status,
source, available_at).

Weather forecasts must be stored as issued (forecast issue time and target
time), so a backtest uses the forecast that existed then, not the actual.
Where archived forecasts are not available for history, record that in
KNOWN-GAPS.md and say how the backtest treats it.

features.build(issue_time, horizon) returns one row per target block with
only data available at issue_time: price lags and rolling statistics by
block and day type, DAM to GDAM spread history, RTM recent levels, demand
and renewable forecasts or their proxies, weather, calendar, share of
blocks at cap or floor recently, and clearing-curve features (supply and
demand slope around the clearing point, MW of supply offered below
selected price steps, margin between cleared volume and the steep part of
the supply curve). Each horizon declares which feature
groups it may use, in config.

Tests: the leakage test of invariant 1 for every horizon; a property test
that perturbing any row with available_at after T leaves build(T, h)
unchanged; snapshot reproducibility (same issue_time, same snapshot id,
identical output).

Done when section 9 Stage 2 checks pass. STOP.
```

### Stage 3: backtest harness and baselines

```
Build the measuring instrument before anything worth measuring.

backtest.run(model, market, horizon, start, end): rolling origin, issuing
exactly as production would at each historical issue time, retraining on
the production retrain schedule (every 15 days), writing to
backtest_forecast (same shape as forecast).

Metrics per market, horizon, lead day and block group (night, solar hours,
evening peak): MAE, RMSE, sMAPE, relative MAE against seasonal naive,
pinball loss at each quantile, P10 to P90 coverage, hit rate for blocks at
cap. For month and year ahead also: error on monthly average price and on
the shape (normalised profile) separately.

Baselines: seasonal naive (same block, same day type, last week); for long
horizons, same month last year scaled by trailing 12-month change.

Output: an HTML and Markdown backtest report per run, committed under
docs/reports/backtests/.

Tests: metrics against hand-computed cases; the harness on a synthetic
series with a known answer; a deliberately leaky model must be caught by
the leakage guard.

Done when section 9 Stage 3 checks pass. STOP.
```

### Stage 4: day-ahead and week-ahead models

```
Build short-horizon models for DAM, then GDAM. Do not touch month or year.

Models: LightGBM quantile (one model per quantile, per lead-day group);
LEAR-style regularised linear on transformed prices; quantile-averaged
ensemble. Handle the cap and floor explicitly: train on a variance-
stabilising transform, model the probability of a block clearing at cap as
a separate classifier, and bound outputs through market_rule. Enforce
non-crossing quantiles.

GDAM: compare (a) a direct model and (b) DAM forecast plus a modelled
spread; keep whichever the backtest favours, and record the result.

Area prices: the MCP forecast is primary. For each bid area, forecast the
area price as MCP plus a congestion spread in two parts: the probability
that the area splits from the MCP in a block, and the size of the spread
when it does, using area history, state demand and renewable output in
the area, and season. An area whose price has almost always equalled the
MCP is issued as the MCP with that fact stated, not given a model of
noise. Report accuracy per area, separately for split and unsplit blocks.

registry: model_version(id, market, horizon, family, trained_at,
train_window, feature_set_hash, code_commit, metrics), champion table,
promotion per invariant 6. forecast.issue(market, horizon, issue_time)
writes to forecast.

Report feature importance and error by block group, season, and day type,
and name the regimes where the model loses to the baseline.

Tests: quantile non-crossing; bounds; determinism given seed and snapshot;
promotion refuses a model that loses to baseline; forecast trigger rejects
update and delete.

Done when section 9 Stage 4 checks pass. STOP.
```

### Stage 5: month-ahead and year-ahead

```
Build the long-horizon engine on a seasonal pricing methodology driven by
demand and supply scenarios. It is not a stretched short-horizon model.

1. Seasonal price bands. Define seasons (from the data, starting from
   summer, monsoon, post-monsoon, winter) and time-of-day bands (night,
   morning, solar hours, evening peak), by day type. For each market, the
   historical price distribution per season and band is the backbone, and
   the 96-block normalised shape per season and day type sits inside it.
   Season and band boundaries live in config/seasons.yaml.

2. State demand and supply scenarios. For each major state: demand
   projection (trend, weather sensitivity from the Google weather history,
   growth assumption) and supply projection (existing fleet, seasonal
   hydro and wind, solar profile, planned outages where known), giving a
   state surplus or deficit per season and band. Aggregate to the
   national net position that the exchange sees.

3. Next-year supply scenario. From capacity_pipeline: capacity expected
   to commission in the next 12 months by fuel, state and month, with a
   slippage assumption, converted to energy by season and band. Three
   named scenarios (base, high supply, low supply), combined with demand
   cases, all in config/scenarios.yaml and editable without code.

4. From balance to price, two methods, reported side by side:
   (a) a small regularised model mapping the national net position per
       season and band to the price level, fitted on history;
   (b) curve re-clearing: take historical clearing curves for the same
       season, band and day type, shift demand and supply by the scenario
       change in MW, and re-intersect to get the scenario price.
   Where they disagree materially, say so and say why.

5. Uncertainty: P10, P50, P90 from backtest residuals by lead month, on
   top of the named scenarios.

6. Area prices: for each bid area, a seasonal congestion premium or
   discount to the MCP per season and band, from history and adjusted by
   the state balances of that area under each scenario.

Month-ahead blends from the week-ahead forecast into the seasonal curve so
the two agree at the join. Year-ahead output per month and per scenario:
P10, P50, P90, round-the-clock, solar-hour, peak and off-peak averages,
the 96-block curve, and the state balance table behind it.

State in the report, with numbers, how skill decays with lead time, how
many observations each fitted relationship rests on, and where the
forecast is no better than the seasonal average.

Tests: curve integrates back to its level; join continuity; scenarios
reproduce from config; re-clearing with zero shift reproduces the
historical MCP within the Stage 1 tolerance; state balances sum to the
national figure; bounds and non-crossing.

Done when section 9 Stage 5 checks pass. STOP.
```

### Stage 6: scheduling, the 15-day cycle, monitoring

```
Make it run unattended.

GitHub Actions workflows, all calling iexf and all runnable by hand:
ingest.yml at the verified publication times with retries; daily-
forecast.yml issuing day-ahead and week-ahead before the bid window;
cycle.yml on the 1st and 16th (refresh, retrain on the rolled window,
backtest, promote, issue all horizons, write
docs/reports/cycles/YYYY-MM-DD.md); backup.yml weekly. Schedules are
written in UTC with the IST time in a comment, and set early enough to
absorb the start delay scheduled workflows can have. Every job is
idempotent, and each run first catches up any missed day.

Keep the job definitions runner-neutral in ops/ and add the launchd
plists and an install script for the Mac mini, untested until the user
moves the runner, and say so in KNOWN-GAPS.md.

monitor: data freshness per source, quality checks, forecast-versus-actual
tracking as actuals arrive, drift alarm when trailing 14-day relative MAE
against naive exceeds a configured threshold, email alerts, iexf status.
A dead-man check: the web app shows, and alerts on, any horizon whose
latest issue is older than its schedule allows.

Degraded mode: if an input is stale at issue time, issue from the best
model whose inputs are fresh, set degraded_flag, and alert.

Tests: a simulated missed day catches up without duplicates; stale input
produces a flagged forecast; restore from backup into a scratch database
branch.

Done when section 9 Stage 6 checks pass. STOP.
```

### Stage 7: interface, exports, runbook

```
Give people the numbers at forecasting.joulewise.tech. No model changes.

web/ (Next.js on Vercel, read-only database role): today's day-ahead for
DAM and GDAM against yesterday's outcome; week view; month and year
curves with scenarios and the state balance tables behind them; an area
selector on every view (national MCP by default); accuracy over time
against baseline; data freshness and job health. Read-only API routes:
forecasts by market, area, horizon and issue; actuals; accuracy; model
registry; health. Exports: one Excel and one CSV per issue with the
96-block quantiles, and the cycle report as HTML.

Deployment protection stays on. Write docs/RUNBOOK.md: what each alert
means, how to re-run a day, how to restore, how to add a holiday or
change a scenario, how to roll back a champion, how to move the job
runner to the Mac mini.

Final: a clean rebuild from the README into a fresh database branch, and
a full backtest report across all markets, areas and horizons as the
acceptance document.

Done when section 9 Stage 7 checks pass. STOP.
```

## 8. Reference data (beliefs to verify in Stage 0)

- IEX DAM and GDAM clear 96 fifteen-minute blocks for the next day in a double-sided closed auction; bidding roughly 10:00 to 12:00 on D-1, results in the early afternoon. GDAM began in October 2021, so its history is short and its volumes thin.
- Regulatory price cap believed to be Rs 10,000/MWh for DAM and GDAM since 2023, higher before that; cap changes are regime breaks and must be in `market_rule`.
- Market coupling across exchanges has been directed by CERC for the day-ahead market; its implementation status changes what "the IEX price" means and must be established.
- Sources: IEX public website, scraped (prices, volumes, bids, aggregate demand and supply curve diagrams); Google weather data under the user's access; CERC monthly market monitoring reports and orders; Grid-India/NLDC and the regional and state load despatch centres (state-wise demand, shortage, generation by fuel, renewables); CEA (state-wise installed capacity, under-construction capacity, coal stock, reservoir levels, load generation balance report); MNRE (renewable additions and pipeline); a public Indian holiday calendar.
- The clearing diagrams may exist only for recent dates or only as images; if history is short, the curve re-clearing method in Stage 5 is limited to that window and the report says so.
- Known price drivers: evening peak scarcity, solar-hour oversupply, heat-driven summer demand, monsoon hydro and wind, coal supply stress, election and festival effects.

## 9. Definition of done

| Stage | Checks before STOP |
|---|---|
| 0 | Placeholder deployed at forecasting.joulewise.tech and refused without authentication; database branches and blob store reachable from CI; IEX reachable from the job runner, or the fallback raised; watcher and CI green on the empty skeleton; `SOURCES.md` has a verified row and a saved fixture for every source to be used, or names it unavailable; `market_rule.yaml` seeded with citations; open questions listed with recommendations |
| 1 | Full history loaded for DAM, GDAM, RTM, national and every bid area; every day has 96 blocks or a listed gap; rebuild from `data/raw/` reproduces `price_actual` exactly; ten random blocks match the IEX site by hand; trigger test passes; clearing curves loaded for all available dates, with the share of blocks whose curve intersection reproduces MCP and MCV within tolerance reported |
| 2 | Leakage and perturbation tests pass for all four horizons; `features.build` reproducible from snapshot; coverage table of each feature by date range in the report |
| 3 | Baseline backtest reports exist for both markets and all four horizons over at least the last 24 months (GDAM: all history); leaky model is caught; metrics unit tests pass |
| 4 | Champion for day-ahead and week-ahead in both markets has relative MAE below 1.0 against seasonal naive over the evaluation window, and P10 to P90 coverage between 70% and 90%; both figures reported per block group; regimes where it loses are named; area-price accuracy reported per area for split and unsplit blocks |
| 5 | Month and year curves issued for both markets under all scenarios; level error and shape error reported separately by lead month against the long-horizon baseline; both balance-to-price methods reported side by side; state balances sum to national; scenarios reproduce from config |
| 6 | Seven consecutive days of unattended daily issues with no manual step; one full cycle completed; missed-day catch-up and restore tests pass; an induced stale input produced a flagged forecast and an email |
| 7 | forecasting.joulewise.tech serves every market, area and horizon behind deployment protection; exports open in Excel; clean rebuild passes; acceptance backtest report committed |

Accuracy is reported as two numbers, never one composite: error on issued forecasts, and the share of scheduled forecasts actually issued without the degraded flag.

## 10. Open questions for the user (answer at Stage 0)

1. Google weather: which product and account (for example the Maps Platform Weather API or Earth Engine), and does it give past forecasts as issued or only current forecasts and history of actuals?
2. GitHub: which account or organisation should own the private repository?
3. Access: who should be able to open forecasting.joulewise.tech (Vercel team members only, or a shared password for others)?
4. Reviewer: which second model family may the agent use for the independent review, and under whose key?
5. Alerts: the email address that should receive them.
