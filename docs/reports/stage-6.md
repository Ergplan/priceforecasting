# Stage 6 report: operations

Date: 2026-12-12.

## What was built

- `iexf daily`: refreshes data, makes up any scheduled issue missed in the last three days (using only data available at its scheduled time), issues day-ahead and week-ahead for DAM and GDAM, runs the checks, records the run. Idempotent.
- `iexf cycle`: refresh, re-backtest, promote or keep, retrain, issue all four horizons, write a cycle report.
- `iexf status`: data freshness, dead-man check on every horizon, drift of issued forecasts against the baseline. `iexf backup`: `pg_dump`; restore is tested.
- Alerts in the `alert` table and by email when SMTP is configured. Fitted models are stored in the database.
- GitHub workflows `ingest`, `daily-forecast`, `cycle`, `backup` (one shared concurrency group), `ops/jobs.yaml`, launchd plists for the Mac mini, `docs/RUNBOOK.md`.

## Real run on 2026-12-12

`iexf cycle --no-backtest` on the build machine (the backtests and promotions had been run by hand just before):

- Prices refreshed from IEX for DAM, GDAM and RTM. **Open-Meteo refused the weather request (HTTP 429, rate limit).**
- First attempt: the refusal stopped the whole job. This was a defect against invariant 7 and was fixed: a failed source is now recorded as an alert and the job continues (`cycle.safe_refresh`, with a test).
- Second attempt: day-ahead and week-ahead were issued for both markets, **flagged degraded** ("weather forecast missing for most target blocks"), with four `degraded` alerts and one `stale_data` alert. Then the scenario step failed on a column name that the test fixture had and the real data did not; fixed, and one failed issue no longer stops the others.
- Third attempt: month-ahead and year-ahead issued for both markets with scenarios. Report: `docs/reports/cycles/2026-12-12.md`.
- Stored: 8 issues, about 400,000 forecast rows; no crossing quantiles; all values within the floor and cap.

First day-ahead outcome (delivery 13 December, issued as of 09:00 on the 12th, results published that afternoon): DAM MAE Rs 309/MWh with 70% of blocks inside P10 to P90; GDAM MAE Rs 878/MWh with 53% inside. One day is an anecdote, not an accuracy figure.

## Not demonstrated

- **Seven consecutive unattended days**: not possible within one session.
- The GitHub workflows have never run: there is no hosted database, no secrets, and raw files are on the build machine (KNOWN-GAPS 45).
- A full `iexf cycle` with its built-in re-backtest was not run end to end in one command; the 730-day re-backtest takes hours and may exceed a hosted runner's limit (KNOWN-GAPS 46).
- Email delivery to a real mailbox; the launchd jobs.
- Open-Meteo's free tier rate-limited a single refresh; production needs the paid plan or a slower fetch (open item).
