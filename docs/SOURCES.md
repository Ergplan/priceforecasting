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
- **robots.txt:** none; the URL returns the site's 404 page (checked 2026-12-12).
- **Terms of use** (`/terms-of-uses`, read 2026-12-12): "You may use the Content only for personal, non-commercial purpose. Except as expressly authorized by IEX you must not download, copy, extract or distribute the Content in any manner." Scraping for a commercial forecasting product is outside what these terms allow without IEX's authorisation. Raised with the user in the Stage 1 report; scraping is the user's decision (rule 8).
- **Publication times:** still not established. `available_at` is therefore assumed for all history: DAM and GDAM at 16:00 IST on the day before delivery, RTM at the start of the delivery block. Both are meant to be later than real publication; the DAM and GDAM figure needs confirming by watching the page on a live day, and the RTM figure is safe by construction for price but not confirmed for `final_scheduled_volume`.
- **Range requests:** 31-day ranges work for all three markets (about 0.3 to 1 MB per page). The full price history took 171 requests.
- **Backfill result (2026-12-12):** DAM and GDAM 1 April 2022 to 12 December 2026, 1,717 days, every day with 96 blocks. RTM the same span, with 2 blocks missing on 17 July 2024 (missing at the source page as fetched).
- **Price caps seen in the data:** up to 20,000 on delivery dates 1 and 2 April 2022; never above 12,000 from 3 April 2022; never above 10,000 after 30 March 2023.

## Other sources

| Source | Status on 2026-12-11 |
|---|---|
| Grid-India / NLDC (grid-india.in, report.grid-india.in, posoco.in) | **Connection reset from this server.** Likely reachable only from Indian networks; needs the Mac mini or another route. State demand and generation data depend on this. |
| CERC (cercind.gov.in) | Reachable. `market_monitoring.html` exists; monthly reports are PDFs under `/<year>/market_monitoring/`. Price cap orders located by search but not yet read: order of 1 April 2022 (Rs 12/kWh, DAM and RTM), extended to all segments on 6 May 2022; order 04/SM/2023 (Rs 10/kWh for segments other than HP-DAM). |
| CEA (cea.nic.in) | Home page reachable; the installed capacity report URL tried returned 404. Correct URLs to be found in Stage 2. |
| National Power Portal (npp.gov.in) | Responds with a redirect; not examined. |
| Google weather | Dropped on 2026-12-12 in favour of open weather data (user decision). |

## Open-Meteo (open weather data), checked 2026-12-12

| Dataset | Endpoint | Use |
|---|---|---|
| Reanalysis actuals (ERA5 family), hourly | `archive-api.open-meteo.com/v1/archive` | Weather actuals and climatology |
| Past forecasts as issued, hourly | `previous-runs-api.open-meteo.com/v1/forecast` with `<variable>_previous_dayN`, N = 1 to 7 | The forecast that existed N days before each hour, for backtests |
| Live forecast, 16 days | `api.open-meteo.com/v1/forecast` | Production forecasts (wired in Stage 6) |

- **No key needed.** Several locations per request; responses are JSON.
- **Points:** 19 points in three groups (12 load centres, 4 solar parks, 3 wind areas) with judgement weights, in `config/weather_points.yaml`.
- **Variables:** temperature and relative humidity at load centres; shortwave radiation at solar parks; 100 m wind speed at wind areas.
- **History of past forecasts:** temperature from at least 2022; radiation, humidity and wind returned no values for mid-2022, so their coverage starts later (exact first dates are in the Stage 2 report's coverage table).
- **`available_at` (assumed):** actuals at valid time plus 7 days (reanalysis runs about 5 days behind); a forecast from the run N days before at valid time minus N days plus 12 hours.
- **`historical-forecast-api.open-meteo.com`** failed on first try and answered later; not used.
- **Terms:** the data is under CC BY 4.0 (attribution required). Open-Meteo's free API is offered for non-commercial use, with a paid plan for commercial use; a commercial deployment should take the paid plan or self-host the open-source server. The underlying model data (ECMWF open data, NOAA GFS, ERA5) is itself openly licensed.
- **Grid-India CDN** (`webcdn.grid-india.in`, monthly report PDF supplied by the user): connection reset from this server, and HTTP 503 through a second route. Reports must be supplied as files or fetched from an Indian network.

## Grid-India monthly operational report (PDF supplied by the user), read 2026-12-12

- **File:** `Monthly_Report_Oct_2026_549.pdf`, 66 pages, from `webcdn.grid-india.in/files/grdw/<year>/<month>/`. The host cannot be reached from the cloud server, so reports are loaded from files with `iexf grid-report <pdf>...`.
- **Parsed now:** table 11, "Actual power supply position": per state, energy requirement and energy met (MU for the month), peak demand and peak met (MW). 42 entities in 5 regions for October 2026; state rows are checked against each regional total and the all-India total (159,873 MU met).
- **Also in the report, not yet parsed:** region-wise installed capacity; daily national maximum demand, energy, hydro, wind and solar generation; 15-minute demand for the peak day; year-on-year comparisons; inter-regional exchange; all-time highs.
- **`available_at` (assumed):** the first day of the second month after the report month (October's report from 1 December). The October report was in a `2026/11/` folder, so real publication is earlier.
- **Dependency:** `pdftotext` from poppler.
- **Coverage (2026-12-13):** ten months, from PDFs the user uploaded: November 2025, January to June 2026, August to October 2026 (40 to 42 states and entities each; state rows reconcile to each regional and the all-India total). Missing: December 2025 and July 2026.
- **Fetch by address (added 2026-12-13):** `iexf grid-report https://webcdn.grid-india.in/files/grdw/<yyyy>/<mm>/<name>.pdf` fetches once and stores the bytes raw. Re-tested from the cloud server on 2026-12-13: connection reset, so this runs only from an Indian network (the user's Mac or the Mac mini). The user confirmed the October 2026 address downloads with `curl` from their Mac. File names carry a number that is not predictable (`_549`), so each month's address has to be read from the Grid-India reports page.
