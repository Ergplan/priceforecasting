# Sources

Checked on 2026-12-11 from a cloud server outside India, with plain GET requests, one at a time, two seconds apart. Fixtures are in `tests/fixtures/raw/iex/`.

## IEX public website (www.iexindia.com)

The site is a server-rendered Next.js app. The data is embedded in the page as JSON (inside `self.__next_f.push` script blocks, with escaped quotes), so one GET returns the numbers; no browser automation and no private API are needed.

| Dataset | URL path under `/market-data/` | Query parameters | Verified |
|---|---|---|---|
| DAM prices and volumes | `day-ahead-market/market-snapshot` | `interval=ONE_FOURTH_HOUR`, `dp=YESTERDAY, TODAY, TOMORROW, LAST_8_DAYS, LAST_31_DAYS or SELECT_RANGE`, `fromDate`, `toDate` as DD-MM-YYYY | Yes |
| GDAM prices and volumes | `green-day-ahead-market/market-snapshot` | same | Yes (yesterday only; range not yet tried) |
| RTM prices and volumes | `real-time-market/market-snapshot` | same | Yes (yesterday only) |
| DAM clearing curve | `day-ahead-market/aggregate-demand-supply` | `date=DD-MM-YYYY`, `fromTime=HH:MM-HH:MM` | Yes |
| GDAM clearing curve | `green-day-ahead-market/aggregate-demand-supply` | same | Yes |

Findings:

- **DAM fields per block:** date, period, purchase_bid, sell_bid, mcv, final_scheduled_volume, mcp (Rs/MWh), congestion (YES/NO). The page also carries daily summary rows (total, max, min, average) that the parser must skip.
- **GDAM fields per block:** purchase bid; sell bid, unconstrained MCV and cleared volume each split into hydro, wind, other RE and DRE; plus price fields (full list to be taken from the fixture in Stage 1).
- **History:** the site states 15-minute data is available from delivery day 1 April 2022. A range request for 1 to 2 April 2022 returned both days. Earlier history at 15-minute resolution is not available from this page.
- **Period label format differs by market:** DAM `00:00 - 00:15`, RTM `00:00-00:15`. Numbers are strings in DAM and RTM, and JSON numbers in GDAM.
- **Clearing curve:** it is data, not only a picture. Each request returns one 15-minute block: cumulative buy demand and sell supply (MW) in price buckets Rs 1,000/MWh wide (10 buckets today). A full day is 96 requests per market. `toTime` did not widen the request to more blocks.
- **Clearing curve history:** present for 1 January 2023 (12 buckets, to Rs 12,000) and for 2024, 2025 and 2026 (10 buckets). Not returned for 5 April 2022. The first available date lies between those and is to be found in Stage 1.
- **Clearing diagram images:** the page gives a JPEG URL per block on `doc.iexindia.com`. A direct request is refused (HTTP 403). Under operating rule 8 this is an explicit block and is not worked around. The bucketed data above is what the engine uses.
- **Area prices: not found.** The page lists 13 bid areas plus `MKT`, and builds a `bidArea` parameter, but the server returned identical national records for `bidArea=S3`, `N2` and `MKT`. The `congestion` flag per block is available. Where it is NO, every area price equals the MCP. The source for area prices in congested blocks is still to be found (see KNOWN-GAPS).
- **Reachability:** every IEX request from this foreign cloud server returned HTTP 200. No throttling seen at about 25 requests.
- **robots.txt and terms of use:** not yet read. To do before the Stage 1 backfill.
- **Publication times:** not yet established (when tomorrow's DAM and GDAM results appear on the page).

## Other sources

| Source | Status on 2026-12-11 |
|---|---|
| Grid-India / NLDC (grid-india.in, report.grid-india.in, posoco.in) | **Connection reset from this server.** Likely reachable only from Indian networks; needs the Mac mini or another route. State demand and generation data depend on this. |
| CERC (cercind.gov.in) | Reachable. `market_monitoring.html` exists; the report list and tables are not yet examined. Price cap orders not yet located. |
| CEA (cea.nic.in) | Home page reachable; the installed capacity report URL tried returned 404. Correct URLs to be found in Stage 2. |
| National Power Portal (npp.gov.in) | Responds with a redirect; not examined. |
| Google weather | Host `weather.googleapis.com` is reachable and returns 403 without a key. Product, key, variables and availability of past forecasts are open questions for the user. |
