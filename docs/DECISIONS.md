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
