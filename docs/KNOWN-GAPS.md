# Known gaps

| # | Gap | Effect | Raised |
|---|---|---|---|
| 1 | Area clearing prices for congested blocks have no identified source | Area price forecasting cannot be built until found; uncongested blocks equal the MCP | Stage 0 |
| 2 | Grid-India sites refuse connections from the cloud server | State demand and supply data cannot be collected from here | Stage 0 |
| 3 | 15-minute price history starts 1 April 2022 | Under five years of history; year-ahead level models rest on few seasons | Stage 0 |
| 4 | Clearing curves are bucketed at Rs 1,000/MWh and start between April 2022 and January 2023 | Curve re-clearing is coarse; interpolation error to be measured in Stage 1 | Stage 0 |
| 5 | Clearing diagram images are refused (403) | Images are not stored; bucketed data is used | Stage 0 |
| 6 | Price cap dates and floor not confirmed from CERC orders | `market_rule` cannot be loaded as fact yet | Stage 0 |
| 7 | Bid area to state mapping is from memory | Must be confirmed before state balances are tied to areas | Stage 0 |
| 8 | Vercel project, database, blob store and GitHub repo not created | Work lives only in a temporary cloud container | Stage 0 |
| 9 | No second-model-family reviewer set up | Independent review cannot run from Stage 1 until chosen | Stage 0 |
| 10 | IEX terms of use, robots.txt and publication times not yet read | To do before the Stage 1 backfill | Stage 0 |
