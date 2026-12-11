# Stage 0 report

Date: 2026-12-11. Run in a temporary cloud container, with a local git repository and no remote.

## Built

- Repository skeleton in the section 5 layout, `pyproject.toml` (uv, ruff, pyright, pytest), `CLAUDE.md`, `.env.example`, `ci.yml`.
- `iexf watch`, green on the skeleton (ruff, format, pyright, 2 tests).
- Six real IEX pages saved as fixtures.
- `docs/SOURCES.md`, `KNOWN-GAPS.md`, `DECISIONS.md`, `ARCHITECTURE.md`; `config/` seeds with `verified` flags.

## Found

- IEX DAM, GDAM and RTM 15-minute prices and volumes are retrievable by plain GET with date-range parameters, from 1 April 2022.
- The clearing curves are retrievable as data: cumulative demand and supply per Rs 1,000/MWh bucket, one block per request, from at least January 2023.
- IEX answered every request from this foreign server.
- Area prices were not found on the pages examined.
- Grid-India sites reset connections from this server.
- The clearing diagram images are refused with 403 and were left alone.

## Section 9 checks for Stage 0

| Check | Result |
|---|---|
| Placeholder at forecasting.joulewise.tech, refused without authentication | Not done: deferred until the GitHub repo exists |
| Database branches and blob store reachable from CI | Not done: same reason |
| IEX reachable from the job runner | Partly: reachable from this cloud server; not tested from GitHub Actions |
| Watcher and CI green on the skeleton | Watcher green; CI workflow written but never run (no remote) |
| `SOURCES.md` has a verified row and fixture for every source to be used | IEX yes. Grid-India, CERC, CEA and Google weather not verified |
| `market_rule.yaml` seeded with citations | Seeded from observed data only; CERC orders not yet cited |
| Open questions listed with recommendations | Below |

Stage 0 is therefore **not complete**.

## Deviations

- Hosting steps deferred (user instruction: start on the server, git later).
- No independent review (not required until Stage 1).

## Open questions

1. Google weather: which product and key? Recommendation: confirm before Stage 2; it does not block Stage 1.
2. Area prices: does the team know where IEX publishes area clearing prices? Recommendation: I search further in Stage 1; if none is public, forecast the congestion flag only.
3. Grid-India: run the state-data collection from the Mac mini in India? Recommendation: yes.
4. GitHub owner for the repo, site access list, reviewer model, alert email (as before).
