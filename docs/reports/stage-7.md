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
4. The acceptance backtest "across all markets, areas and horizons" exists for both markets and all four horizons (reports under `docs/reports/backtests/`), not for areas.

## Final check

`iexf watch --once` on 2026-12-12 after all stages: green. ruff, format and pyright clean; 133 engine tests pass; web type check and 10 web tests pass; `next build` succeeds.

## Independent review

See the section appended after the review (stages 4 to 7 were reviewed together, by a fresh-context reviewer from the same model family; no second-family model was available: the connected OpenAI key has expired).
