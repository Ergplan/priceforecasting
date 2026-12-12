# Stage 2 report

Date: 2026-12-12. Run in the cloud container with local Postgres 16. Code is in github.com/Ergplan/priceforecasting.

## Built

- **Open weather data** (Open-Meteo): reanalysis actuals and past forecasts as issued, for 19 points (12 load centres, 4 solar parks, 3 wind areas). `iexf ingest weather`.
- **Feature store:** `features.build(view, issue_time, horizon, market)` for day-ahead, week-ahead, month-ahead and year-ahead, DAM and GDAM. It filters every observation to `available_at <= issue_time` in one place and refuses to run if the first target day is already published. `iexf features` writes Parquet snapshots named by content hash.
- **Grid-India monthly report parser** (`iexf grid-report <pdf>`): state-wise energy requirement, energy met, peak demand and peak met, checked against the report's regional and national totals.
- 65 tests; watcher green (ruff, format, pyright, pytest).

## Feature groups

| Group | Features | Horizons |
|---|---|---|
| calendar | weekday, weekend, national holiday, month, day-of-year and block cycles | all |
| price_recent | DAM and GDAM same-block lags 1, 2, 3, 7 from the latest available day and its age; 7-day mean, max, volume, bid ratio, share at cap; latest day mean, max, min; GDAM minus DAM | day, week |
| price_seasonal | 28-day same-block mean by day type; trailing 365-day mean; same month last year | all |
| rtm_recent | latest 96 RTM blocks: same block, mean, max | day |
| weather_forecast | temperature, humidity, solar radiation, 100 m wind from the most recent run available, with its lead | day, week |
| weather_normal | climatology of the same series from reanalysis already available | all |
| curve | latest full clearing curve: supply offered up to Rs 3,000 and Rs 5,000, total supply and demand | day |

## Data coverage

| Data | From | To | Rows | Note |
|---|---|---|---|---|
| DAM, GDAM, RTM prices | 2022-04-01 | 2026-12-12 | 494,442 | unchanged from Stage 1 |
| Clearing curves | 2026-12-10 | 2026-12-12 | 11,520 | three days only |
| Weather actuals, all four variables | 2022-03-01 | 2026-12-12 | 1,300,512 | |
| Temperature forecasts, leads 1 to 7 | 2022-03-01 | 2026-12-12 | 3,476,592 | |
| Humidity and radiation forecasts | 2024-01-19 | 2026-12-12 | 2,837,184 | null before |
| Wind forecasts | 2024-02-16 | 2026-12-12 | 517,986 | null before |
| State demand (monthly) | 2026-10 | 2026-10 | 42 | one report |

## Section 9 checks for Stage 2

| Check | Result |
|---|---|
| Leakage and perturbation tests pass for all four horizons | Yes: on synthetic data for both markets at nine issue times (including midnight IST, UTC day boundaries and the second before results), and on the real database at three issue times for all horizons and markets |
| `features.build` reproducible from snapshot | Yes: same inputs give the same content hash; the Parquet reads back identical |
| Coverage table of each feature by date range | Above |

Real-data run: one build takes 40 to 120 ms, so a five-year daily backtest is a matter of minutes.

**Not built from the Stage 2 prompt:** all-India and state demand series, generation by fuel, renewable generation, installed capacity and pipeline, coal stock, reservoirs, fuel prices, CERC report tables, and therefore demand and renewable-output features. The sources that hold them are unreachable from this server or not yet examined. Stage 2 is **not complete** against the prompt; the feature store itself is.

## Review

Same limitation as Stage 1: no second model family was available, so a fresh-context reviewer of the same family was given only the diff, `CLAUDE.md` and the stage prompt.

| Finding | Action |
|---|---|
| Weather availability is a formula, with thin margins | Margins widened (actuals 7 days, runs 12 hours); still an assumption: KNOWN-GAPS 24 |
| A revised weather value kept its original availability | Fixed: it takes the fetch time of the revising file; test added |
| Weather aggregate silently re-weighted when a point was missing | Fixed: no aggregate unless every point is present; test added |
| No guard against issuing after the target's results are out | Fixed: `build` raises; test added |
| Block-to-weather-hour match was off by up to an hour (IST is UTC+5:30) | Fixed: nearest hour for instantaneous values, end of hour for hourly means |
| "Same month last year" accepted a part month | Fixed: whole month required |
| Curve features could use a day with some blocks missing; share-at-cap turned missing into 0; bid ratio could divide by zero; unknown feature group names ignored | Fixed |
| Parsed weather could not be rebuilt from raw | Fixed: `iexf rebuild` covers weather; a bug this exposed (temporary table reused inside one transaction) fixed and tested |
| Leakage test used one issue time and few columns | Extended: nine issue times, a boundary test, bid columns |
| No test of the actuals path | Added with a real fixture |
| Price caps are not filtered by `available_at` | By design: regulation in force on past dates; comment corrected |
| Lag meaning differs by horizon; RTM features lack an age | Not resolved: KNOWN-GAPS 28, 29 |
| Missing features and sources | Not resolved: KNOWN-GAPS 19, 23, 30 |

The fixes were not re-reviewed.

## Deviations

- Weather source changed from Google to open data (user decision); `CLAUDE.md` and the master prompt updated.
- A table `state_month` and the Grid-India parser were added after the user supplied a report.
- Features are built in memory from a `DataView`, not by SQL per call.

## Open questions

1. **Grid-India reports.** Can you upload the monthly reports back to April 2022 (56 files)? The parser takes any number at once. The same reports hold daily national demand, hydro, wind and solar, which I can parse next.
2. **IEX terms of use** (from Stage 1): still undecided, so the clearing-curve history is still three days.
3. **Open-Meteo:** its free service is for non-commercial use. For production, take its paid plan or self-host. Acceptable?
4. **Reviewer:** a working key for a second model family is still needed.
