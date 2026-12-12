# Known gaps

| # | Gap | Effect | Raised |
|---|---|---|---|
| 1 | Area clearing prices for congested blocks have no identified source | Area price forecasting cannot be built until found; uncongested blocks equal the MCP | Stage 0 |
| 2 | Grid-India sites refuse connections from the cloud server | State demand and supply data cannot be collected from here | Stage 0 |
| 3 | 15-minute price history starts 1 April 2022 | Under five years of history; year-ahead level models rest on few seasons | Stage 0 |
| 4 | Clearing curves are bucketed at Rs 1,000/MWh and start between April 2022 and January 2023 | Curve re-clearing is coarse; interpolation error to be measured in Stage 1 | Stage 0 |
| 5 | Clearing diagram images are refused (403) | Images are not stored; bucketed data is used | Stage 0 |
| 6 | Price cap dates are read from the data itself and from reports of the CERC orders, not from the orders | The bounds check is partly circular until the orders are read; `market_rule.verified` is false | Stage 0 |
| 7 | Bid area to state mapping is from memory | Must be confirmed before state balances are tied to areas | Stage 0 |
| 8 | Vercel project, database, blob store and GitHub repo not created | Work lives only in a temporary cloud container | Stage 0 |
| 9 | No second-model-family reviewer set up | Independent review cannot run from Stage 1 until chosen | Stage 0 |
| 10 | IEX terms of use forbid downloading or extracting content except for personal, non-commercial use | Commercial use of scraped data needs IEX's authorisation or a licence; user decision pending | Stage 1 |
| 11 | Publication times not observed; `available_at` is assumed for all history | Backtests rest on the assumption (16:00 IST D-1 for DAM and GDAM) until a live day is watched | Stage 1 |
| 12 | `final_scheduled_volume` (stored as `cleared_mw`) may be final only after delivery but shares the price's `available_at` | Stage 2 must not use `cleared_mw` as a feature until this is settled; `unconstrained_mw` is safe | Stage 1 review |
| 13 | A revised price overwrites the stored one; the old value survives only in `audit_log` | A backtest issued between the original and the revision cannot see the original value. No revision has occurred yet | Stage 1 review |
| 14 | Clearing-curve history is not backfilled: 96 requests per market per day, about 270,000 requests for full history | Only the most recent days are loaded; the rest needs a nightly budgeted job over months, or a licence | Stage 1 |
| 15 | Curve check compares the crossing price step with the MCP only, not the crossing volume with the MCV | Volume consistency unmeasured | Stage 1 |
| 16 | Raw files are on local disk, not a blob store | Moves when the Vercel blob store exists; only `store/raw.py` changes | Stage 1 |
| 17 | The independent review was run by a model of the same family as the builder (the second-family key had expired) | Rule 15 not fully met | Stage 1 |
| 18 | RTM is missing 2 blocks on 17 July 2024 | Listed, not filled | Stage 1 |
