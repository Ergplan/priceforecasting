# Runbook

How to operate the IEX price forecasting engine. Every command is the `iexf` CLI and needs
only the environment variables in `.env.example` (`DATABASE_URL`, optionally `SMTP_URL`,
`ALERT_EMAIL_TO`, `IEXF_USER_AGENT`). Times are IST.

Rule for every procedure below: **run one model job at a time.** Training and backtests use
all cores; two at once are slower than one after the other and can run out of memory. The
GitHub workflows share one concurrency group for this reason.

## 1. What runs, and when

| Job | Command | Schedule (IST) | What it does |
|---|---|---|---|
| Ingest | `iexf ingest prices`, `iexf ingest weather` | several times a day | Fetches new IEX prices and weather; stores raw bytes, then parses and loads |
| Daily forecast | `iexf daily` | 09:02 every day | Refreshes data, makes up any issue missed in the last three days, issues day-ahead and week-ahead for DAM and GDAM, runs the checks |
| Cycle | `iexf cycle` | 1st and 16th of each month | Refreshes data, re-runs backtests, promotes or keeps champions, retrains, issues all four horizons, writes `docs/reports/cycles/<date>.md` |
| Backup | `iexf backup` | weekly | `pg_dump` in custom format |
| Status | `iexf status` | on demand | Prints every check; exit code 1 if one fails |

Schedules are defined once in `ops/jobs.yaml`; `.github/workflows/` and `ops/launchd/` are
two renderings of that table.

## 2. Alerts

An alert is a row in the `alert` table, shown on the "Data and jobs" page, and an email when
`SMTP_URL` and `ALERT_EMAIL_TO` are set. A failed workflow also shows red in GitHub.

| Kind | Meaning | What to do |
|---|---|---|
| `stale_data` | The newest IEX prices or weather are older than `config/monitor.yaml` allows. DAM and GDAM prices for a delivery day are expected the afternoon before | Run `iexf ingest prices --market DAM` (or GDAM, RTM) or `iexf ingest weather`. If IEX returns a login wall, CAPTCHA or block, stop: do not work around it. The next forecast is still issued, flagged degraded |
| `missed_issue` | A horizon has no issue within its allowed age (26 hours for day and week ahead, 17 days for month and year ahead) | Run `iexf daily`; it makes up scheduled issues of the last three days using only data available at their scheduled time. A day-ahead or week-ahead issue whose first target day is already published is not made (it would not be a forecast) and stays recorded as missed. Older gaps stay gaps |
| `degraded` | A forecast was issued with an input missing (for example weather coverage below the minimum). The forecast row carries `degraded_flag` | Fix the source, then leave the issue as it is. The next issue will be clean. Forecast rows are never edited |
| `drift` | Over the trailing 14 days the issued forecasts' error relative to the seasonal naive exceeded 1.5 times the champion's backtest value (limit never above 1.15) | Look at the Accuracy page. Run `iexf cycle` to re-backtest and retrain. If a champion is now worse than its predecessor, roll it back (section 6) |
| `job_failed` | A daily or cycle job raised an error; the alert body has the message | Read the workflow log, fix, re-run the job. Jobs are idempotent |

## 3. Re-run a day

Forecasts are append-only. A re-run never overwrites; it creates a new issue or does nothing.

- Today's issue is missing: `iexf daily`. It skips issues that already exist.
- A day in the last three days was missed: `iexf daily` makes it up automatically.
- Issue as of a chosen time (for a test, or a missed day further back):
  `iexf daily --now "2026-12-10 09:00" --no-refresh`. Features use only rows with
  `available_at` at or before that time.
- One market and horizon only: `iexf forecast --market DAM --horizon day_ahead --issue "2026-12-12 09:00"`.
- Reload prices for a day whose download failed: `iexf ingest prices --market DAM --since 2026-12-10 --to 2026-12-10`.
  Raw files are cached by URL; a file already stored is not fetched again.
- Rebuild the parsed tables from the stored raw files: `iexf rebuild`.

## 4. Restore

The database is the only state; raw downloads are kept as files under `data/raw/` (in the
Blob store in production).

1. Create an empty database (on Neon: a new branch or database; locally `createdb iexf_restore`).
2. `pg_restore --no-owner --exit-on-error --dbname="$NEW_DATABASE_URL" <dump file>`.
   Never restore over the live database.
3. `DATABASE_URL="$NEW_DATABASE_URL" iexf status` to confirm the data is there.
4. Point `DATABASE_URL` (GitHub secret) at the restored database, re-create the web role with
   `ops/readonly-role.sql`, and update `DATABASE_URL_READONLY` in Vercel.
5. `iexf daily` fills any issue missed during the outage (last three days).

For a mistake made minutes ago, Neon point-in-time restore is faster than a dump. A restore
from a dump is exercised by `tests/forecast/test_cycle.py`.

## 5. Add a holiday, change a scenario

- **Holiday:** add the ISO date under `extra:` in `config/holidays.yaml`, commit, then
  `iexf train` so the models see it. The national list comes from the `holidays` package.
- **Scenario:** edit `config/scenarios.yaml` (each case is a shift in supply or demand as a
  share of cleared volume). The next `iexf cycle` re-clears the stored curves and stores the
  new cases beside `base`. Earlier issues keep the scenarios they were issued with.
- **Monitoring thresholds:** `config/monitor.yaml`.
- **Price cap or floor change:** add a dated row to `config/market_rule.yaml` and run
  `iexf migrate`. Forecasts are bounded by the rule in force on each delivery date.

## 6. Roll back a champion

`iexf promote --market DAM --horizon day_ahead --revert "reason for the record"`

This appends a new row to the `champion` log re-recording the previous champion; nothing is
deleted. The next issue uses it. To promote by hand after a backtest:
`iexf promote --market DAM --horizon day_ahead --family lgbm`; it is refused unless the
family's backtest beats both the current champion and the seasonal-naive baseline.

## 7. Move the job runner to the Mac mini

Untested until the move; treat the first week as a trial with the GitHub schedules still on.

1. Install `uv`, PostgreSQL client tools and the repository; `uv sync`.
2. Set the machine time zone to Asia/Kolkata.
3. Put the environment variables in a file readable only by the job user (never in git).
4. `ops/launchd/install.sh` copies the five plists to `~/Library/LaunchAgents` and loads them.
5. Run `iexf status` and one `iexf daily --no-refresh` by hand.
6. After seven clean days, disable the schedules in `.github/workflows/` (keep `ci.yml`).

## 8. Web app

`web/` reads the database through the role `iexf_web` (SELECT on the tables the pages need,
nothing else). It never computes a forecast.

- Local: `cd web && npm install && npm run dev` with `DATABASE_URL_READONLY` in `web/.env.local`.
- Checks: `npm run typecheck`, `npm test`, `npm run build`.
- Production: Vercel project `joulewise-forecasting` (team Aayuda Energy), served at
  `forecasting.joulewise.tech`, functions in region `iad1`, Node 22, public since 2026-12-12 (user decision): no login on the
  domain or on `joulewise-forecasting.vercel.app`; Vercel Authentication still covers the
  per-deployment URLs. To close it again set the project's Vercel Authentication to all deployments. First deployed on
  2026-12-12 by uploading the files of `web/` (the project is not linked to the Git repository
  yet, because the web code is not on the default branch). Redeploy the same way, or link the
  repository with root directory `web` once the branch is merged.
- Hosted database: Neon `joulewise-forecasting-db` (Vercel Marketplace, free plan, region
  us-east-1), connected to the project; functions run in `iad1` beside it. The site reads it
  through `DATABASE_URL_READONLY` (sensitive, production): role `iexf_web`, pooled host.
  If the variable is missing or the database is down, every page shows "The forecast database
  cannot be read" (`web/app/error.tsx`) and no numbers.
- The Neon database was loaded on 2026-12-12 as a copy of the build container's database:
  every table in full except `weather`, of which only the last three days were copied (the
  full table is 2.2 GB; the free plan allows 1 GB; the pages read it only for the freshness
  line on the health page). The build session cannot reach port 5432, so the copy went over
  Neon's SQL-over-HTTPS endpoint, not `pg_restore`. Triggers and indexes were created from
  `pg_dump --section=post-data`.
- Until a runner publishes to Neon, the site shows the state of that copy and goes stale
  (refreshed by hand on 2026-12-12 and 2026-12-13).

## 9. Job database, site database and raw store

The jobs need the full history (3.2 GB, weather 2.2 GB); the site needs a fraction of it
(0.3 GB). So the jobs run on their own database (`DATABASE_URL`) and copy what the pages
read to the site's database after each daily and cycle run:

- `PUBLISH_DATABASE_URL`: the Neon owner connection string (not the read-only role).
  `iexf publish` applies migrations there, then inserts only rows the site lacks, one
  table per transaction. Safe to re-run; a failure leaves earlier tables published.
- `BLOB_READ_WRITE_TOKEN`: the private Vercel Blob store. Raw downloads are uploaded before
  they are recorded; a runner without a local copy reads from the store. Run
  `iexf raw-push` once after setting it, to copy the raw files already on disk.
  `iexf backup` also copies each weekly dump to `backups/` in the store.
- On GitHub Actions both are repository secrets (they are already referenced by
  `daily-forecast.yml`, `cycle.yml`, `ingest.yml`, `backup.yml`); on the Mac mini they go in
  the job user's `.env` (section 7). The workflows run on schedule only from the default
  branch.
- If `DATABASE_URL` itself points at the site's database, leave `PUBLISH_DATABASE_URL`
  unset; `iexf publish` then does nothing.
