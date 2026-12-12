# Stage 7 report: interface, exports, runbook

Date: 2026-12-12.

## What was built

- `web/`: Next.js app reading the database through the role `iexf_web` (SELECT on named tables only; write attempts are refused, checked). It never computes a forecast.
  - Day ahead: DAM and GDAM, 96 blocks with the P10 to P90 range, against the outcome once published (before that, the latest published day), realised error and coverage tiles.
  - Week ahead by block and by day. Month ahead and year ahead: price curve, scenario changes against base over the same blocks, month by hour table, how the scenario effects were derived, state balance table.
  - Accuracy: every backtested model with the baseline beside it, champion by time of day, issued forecasts against outcomes, champion log. Data and jobs: freshness, latest issues, job runs, alerts, cycle reports as HTML.
  - Read-only API: `/api/forecast`, `/api/issues`, `/api/actuals`, `/api/accuracy`, `/api/registry`, `/api/health`. Exports: `/api/export` gives one CSV or Excel file per issue.
  - Charts have a hover read-out, a legend, a table view and a dark mode; the two series colours were checked with the palette validator.
- `docs/RUNBOOK.md`; `ops/readonly-role.sql`; web checks added to CI and to `iexf watch`.

## Checks

- `npm run typecheck`, `npm test` (10 tests), `npm run build`: pass.
- Every page and API route was loaded against the real local database with the real forecasts; screenshots were inspected in light and dark mode; no console errors. A bad parameter returns 400.
- Final engine check: see "Final check" below.

## Not done

1. **Not deployed.** The Vercel project, the Neon database and the Blob store do not exist; the user deferred them. The site runs only on the build machine. Deployment protection is therefore not yet configured.
2. The area selector offers only the national price (no area data).
3. No clean rebuild into a fresh Neon branch; a restore from a dump into an empty local database is tested.
4. No chart of accuracy over time; the Accuracy page has tables. Issues older than the newest 30 per market and horizon cannot be selected or exported.
5. The acceptance backtest "across all markets, areas and horizons" exists for both markets and all four horizons (reports under `docs/reports/backtests/`), not for areas.

## Final check

`iexf watch --once` on 2026-12-12 after all stages and the review fixes: green. ruff, format and pyright clean; 139 engine tests pass; web type check and 10 web tests pass; `next build` succeeds.

## Independent review

Stages 4 to 7 were reviewed together by a fresh-context reviewer given only the diff, `CLAUDE.md`, the stage prompts and the draft reports. It was a model of the same family as the builder: no second-family model was available (the connected OpenAI key has expired). **A second-family review is still owed.**

Result: no path was found by which data from after the issue time reaches a feature, a training row or a backtest score; no update or delete of a forecast or raw row; the web app only reads; no SQL injection.

Defects found and fixed:

| Finding | Fix |
|---|---|
| Catch-up and late issues were written after their outcome was published and scored as live forecasts (this included the first real day-ahead issue) | Short-horizon issues are refused once the first target day is published; tracking, drift and the web count only forecasts written before their outcome |
| Drift limit of 0.9 in permanent alarm for week-ahead | Limit derived from the champion's backtest |
| Promotion compared with the champion's old score; no demotion | Compares with the champion's newest backtest; demotion to the baseline |
| Database password on the `pg_dump` command line and in its error text | Passed through the environment; errors carry no arguments |
| Error text stored in alerts and shown on the web could carry a URL with a key | Credentials scrubbed before storing |
| Jobs exited 0 after a failed refresh | Exit 1 |
| Health page: degraded flag read from one block; RTM shown as late when it was on time | Fixed |
| Live accuracy shown without a baseline | Baseline MAE beside it |
| Report claims not supported by the code (audit described as re-issuing, thread-count independence, the week-ahead join, the first outcome) | Reports corrected |
| `web/app/api/export/route.ts` missing from the diff | It was hidden by an `export/` ignore rule; rule fixed, file committed |

Findings left open, with the reason:

- The champion is looked up as of now, not as of the issue time, so a catch-up issue (at most three days back) can use a champion promoted in between. Small; recorded as KNOWN-GAPS 52.
- The leakage audit uses a shorter training window than the scored run and does not cover the week-ahead join or scenarios (KNOWN-GAPS 53).
- A backtest or training issue whose features cannot be built is skipped and counted, not fatal; promotion does not look at the skipped count (KNOWN-GAPS 54).
- Not tested: the CLI commands beyond `--help`, `compare.write`, the backtest-level ensemble combine, the email sender, the web queries and routes, re-clearing against real curves (KNOWN-GAPS 55).
- The forecast trigger guards against mistakes, not against the table owner; models are stored as pickles whose digest proves integrity, not origin (KNOWN-GAPS 56).
- GitHub cancels older pending runs in a shared concurrency group, so a long cycle can cause a scheduled ingest to be dropped (KNOWN-GAPS 57).
