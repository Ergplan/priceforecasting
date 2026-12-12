# Decisions

| Date | Decision | By |
|---|---|---|
| 2026-12-11 | IEX data is scraped from the public website, including the clearing diagrams | User |
| 2026-12-11 | Weather from Google weather data | User |
| 2026-12-11 | Long horizons use seasonal pricing on state demand-supply scenarios and a next-year supply scenario | User |
| 2026-12-11 | Day-ahead and week-ahead issued daily; full cycle every 15 days | User |
| 2026-12-11 | All major states; national MCP plus area prices | User |
| 2026-12-11 | Host on Vercel at forecasting.joulewise.tech for now | User |
| 2026-12-11 | Start building in the cloud session; GitHub later | User |
| 2026-12-11 | Clearing diagram JPEGs are not fetched because the image host refuses direct requests; bucketed curve data is used instead | Agent, under rule 8 |
| 2026-12-11 | Vercel project, database and blob store are deferred until the GitHub repo exists; local Postgres 16 is used for development meanwhile | Agent |
| 2026-12-12 | `available_at` for history is assumed, on the late side: 16:00 IST D-1 for DAM and GDAM, block start for RTM | Agent |
| 2026-12-12 | A revised value takes the fetch time of the revising file as `available_at`; the old price is kept in `audit_log` | Agent, after review |
| 2026-12-12 | A stored page is reused only if it was fetched two or more days after its last delivery date | Agent, after review |
| 2026-12-12 | Clearing-curve bulk backfill is not started until the user decides on the IEX terms of use | Agent |
| 2026-12-12 | Weather from open data (Open-Meteo) instead of Google weather | User |
| 2026-12-12 | Code lives in github.com/Ergplan/priceforecasting | User |
| 2026-12-12 | Features are built in memory from a `DataView` filtered by `available_at`, so backtests can call `features.build` thousands of times through the same code path as production | Agent |
| 2026-12-12 | Price lags are counted back from the latest fully available delivery date, with its age as a feature, rather than from the target date | Agent |
| 2026-12-12 | Grid-India monthly reports are loaded from PDF files supplied by the user | User supplied the file; agent |
| 2026-12-12 | Weather delays widened after review: actuals 7 days, forecast runs 12 hours | Agent, after review |
| 2026-12-12 | A weather aggregate exists only when every point of its group has a value | Agent, after review |
| 2026-12-12 | IEX price data may be used by the company (answer to the terms-of-use question raised in Stage 1). The bulk clearing-curve backfill stays on hold until confirmed separately | User |
| 2026-12-12 | Forecasts come from several models, not one: the Stage 4 model set (LightGBM quantile, regularised linear, seasonal naive) is scored side by side in the backtest and combined by quantile averaging; confirms the locked decision | User |
| 2026-12-12 | User asked to continue the build for 8 hours without stopping at each stage; stage reports are still written and pushed per stage | User |
| 2026-12-12 | Backtest forecasts are stored as Parquet, not in a `backtest_forecast` table (millions of rows per run); run records and metrics are in the database | Agent |
| 2026-12-12 | Cap handling: a classifier gives P(block clears at cap); each quantile above 1 minus that probability is set to the cap | Agent |
| 2026-12-12 | Primary metric for promotion: relative MAE against the seasonal naive over the whole backtest window; the champion table is an append-only log | Agent |
| 2026-12-12 | Models are refitted on the 1st and 16th on a trailing 365 days of issues | Agent |
