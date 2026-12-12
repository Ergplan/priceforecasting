# Stage 1 report

Date: 2026-12-12. Run in a temporary cloud container with local Postgres 16 and a local git repository.

## Built

- Schema (`001_init.sql`): `raw_file`, `market_rule`, `price_actual`, `clearing_curve`, `audit_log`, with triggers that reject any write to the price and curve tables outside `iexf.store.load`, and any change to `raw_file`.
- `iexf ingest prices` and `iexf ingest curves`: polite, cached, resumable; raw bytes hashed and stored before parsing.
- `iexf quality`, `iexf rebuild`, `iexf migrate`.
- 24 tests, watcher green (ruff, format, pyright, pytest).

## Loaded

| Market | Span | Days with 96 blocks | Blocks | Congested blocks |
|---|---|---|---|---|
| DAM | 2022-04-01 to 2026-12-12 | 1,717 of 1,717 | 164,832 | 3,301 |
| GDAM | 2022-04-01 to 2026-12-12 | 1,717 of 1,717 | 164,832 | 940 |
| RTM | 2022-04-01 to 2026-12-12 | 1,715 of 1,717 | 164,778 | 3,930 |

RTM gaps: 17 July 2024 has 94 blocks; 12 December 2026 was still in progress when fetched. The price history took 171 requests.

Clearing curves: 10 to 12 December 2026 only, DAM and GDAM, 576 blocks, 11,520 rows, 576 requests.

## Section 9 checks for Stage 1

| Check | Result |
|---|---|
| Full history loaded for DAM, GDAM, RTM, national | Yes, from 1 April 2022 (the first date the source offers at 15-minute resolution) |
| ...and every bid area | **No.** No source for area prices found. The congestion flag per block is loaded |
| Every day has 96 blocks or a listed gap | Yes |
| Rebuild from raw reproduces the tables exactly | Yes: checksums of `price_actual` (494,442 rows) and `clearing_curve` identical before and after `iexf rebuild` |
| Ten random blocks match the IEX site by hand | Yes, 10 of 10, re-fetched and extracted by a separate script |
| Trigger test passes | Yes, including on a production-style connection after a load |
| Clearing curves loaded for all available dates | **No.** Three days only (see open question 1) |
| Share of blocks whose curve reproduces MCP and MCV within tolerance | MCP: crossing price step is the MCP's step or a neighbour in 576 of 576 blocks; the same step in 404 of 576 (DAM 224 of 288, GDAM 180 of 288). MCV: not checked |

Stage 1 is therefore **not complete**: area prices and the curve history are outstanding.

## Review

Rule 15 asks for a reviewer from a different model family. The second-family key available here had expired, so the review was run by a fresh-context model of the same family, given only the diff, `CLAUDE.md` and the stage prompt. Findings and what was done:

| Finding | Action |
|---|---|
| Connection was not autocommit: the writer flag stayed set after the first load, and a whole run was one transaction, so a failure lost everything | Fixed (`db.connect` autocommit); test added on a production-style connection |
| A revised price kept the original `available_at` | Fixed: a revision takes the revising file's fetch time; old price kept in `audit_log`; test added |
| A page fetched before a day was final could be reused for ever | Fixed: reuse only if fetched two or more days after delivery; test added |
| Rebuild could leave tables empty if it failed midway | Fixed: clear and rebuild in one transaction |
| A page with no records section parsed as empty without error | Fixed: raises; test added |
| Bucket rounding by truncation; plain `ValueError` from bad curve records; RTM accepted by `ingest curves`; unused function; relative raw path | Fixed |
| Missing tests: INSERT case for the trigger, curve crossing logic, budget and resume, fetch refusal | Added |
| A Stage 0 test had been removed | Restored |
| `cleared_mw` may only be final after delivery | Not resolved by code: KNOWN-GAPS 12 |
| No revision history table | Not resolved: KNOWN-GAPS 13 |
| Cap dates inferred from the data make the bounds check circular | Not resolved: KNOWN-GAPS 6 |
| Blob storage, area prices, MCV check missing | Not resolved: KNOWN-GAPS 16, 1, 15 |

The fixes were not re-reviewed.

## Deviations

- Raw files are on local disk, not a blob store.
- `price_actual` has extra columns: `unconstrained_mw`, `congestion`, `components` (GDAM hydro, wind, other RE and DRE volumes, as the source publishes them), `available_at_basis`.
- `clearing_curve` stores the lower and upper bound of each price step.
- Loads are row by row; a full rebuild of 506,000 rows takes about five minutes.

## Open questions

1. **IEX terms of use.** They allow only personal, non-commercial use and forbid downloading or extracting content without IEX's authorisation. The price history is already loaded (171 requests). The full curve history would be about 270,000 requests. Recommendation: do not start that until you decide; ask IEX for a data licence or written permission.
2. **Area prices.** No public source found. Recommendation: forecast the congestion flag for now.
3. **Publication time.** Is 16:00 IST on D-1 a safe assumption for when DAM and GDAM results are public? Recommendation: I confirm by polling the page on one live day.
4. **Reviewer.** A working key for a second model family is needed for rule 15.
