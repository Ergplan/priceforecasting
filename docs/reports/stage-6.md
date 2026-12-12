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

**These first issues are not live forecasts.** The run was made in the evening of 12 December, after IEX had published the results for the 13th. The day-ahead issue for the 13th was built only from data available at 09:00 (the same rule as the backtest), but it was written after its outcome was public, so it proves that the pipeline runs, not that it forecasts. The review caught that such rows were stored and scored like live ones. Fixed: a short-horizon issue whose first target day is already published is now refused and recorded as missed (`cycle.outcome_published`), and the accuracy tracking, the drift check and the web pages count only forecasts written before their outcome became available. The existing rows stay (forecasts are append-only) and are excluded from every accuracy figure by that rule.

## Fixed after review

- Drift check: the fixed limit of 0.9 would have been in permanent alarm for week-ahead (backtest 0.91 to 0.94). The limit is now the champion's backtest value times 1.5, at most 1.15.
- Promotion compares a challenger with the champion's newest backtest over the same issues, not with its score at promotion time; a champion that no longer beats the baseline is demoted to the baseline (appended to the log).
- Backup and restore pass the database connection through the environment; the password no longer appears on a command line or in an error. Alert text and job summaries are scrubbed of credentials.
- `iexf daily` and `iexf cycle` exit non-zero when the data refresh failed or an issue was missed, so the workflow shows red.

## Not demonstrated

- **Seven consecutive unattended days**: not possible within one session.
- The GitHub workflows have never run: there is no hosted database, no secrets, and raw files are on the build machine (KNOWN-GAPS 45).
- A full `iexf cycle` with its built-in re-backtest was not run end to end in one command; the 730-day re-backtest takes hours and may exceed a hosted runner's limit (KNOWN-GAPS 46).
- Email delivery to a real mailbox. The launchd plists are untested and incomplete against `ops/jobs.yaml` (no weather ingest job, one of three price ingest times, one of two status times).
- The cycle does not make up a missed 1st or 16th; only the dead-man check reports it.
- Open-Meteo's free tier rate-limited a single refresh; production needs the paid plan or a slower fetch (open item).
