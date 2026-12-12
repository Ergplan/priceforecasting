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
| 19 | Grid-India hosts (including the CDN) are unreachable from the cloud server; state demand is loaded from monthly report PDFs handed over as files, and only October 2026 has been supplied | One month of state data; no daily or 15-minute demand or generation series, so no demand or renewable-output features yet | Stage 2 |
| 20 | Weather weights per point are judgement, not load or capacity data | Aggregates are approximate until state data exists | Stage 2 |
| 21 | Past forecasts of radiation, humidity and wind start later than temperature | Early backtest folds have temperature forecasts only; the other weather features are null there | Stage 2 |
| 22 | Open-Meteo's free API is for non-commercial use | Paid plan or self-hosting needed for commercial production | Stage 2 |
| 23 | No slow fundamentals (installed capacity, pipeline, coal stock, reservoirs, fuel prices) and no CERC report tables ingested | Long-horizon features are price seasonality, climatology and calendar only | Stage 2 |
| 24 | Weather `available_at` is assumed, not observed | Forecast-lead selection in backtests rests on the 6-hour run delay assumption | Stage 2 |
| 25 | Holidays come from the open-source `holidays` package (national list); state holidays and festival effects are not modelled separately | Calendar features are coarse | Stage 2 |
| 26 | Clearing curves exist for three days only | Curve features are null for all history; they cannot help a backtest yet | Stage 2 |
| 27 | `features.build` refuses an issue time after the first target day's results are published | By design: a backtest cannot be handed its own answer | Stage 2 review |
| 28 | Lag features are relative to the latest available day, so `dam_lag7` is the target's weekday only for day-ahead; `lead_day` and `*_age_days` carry the offset | Models must use those columns | Stage 2 review |
| 29 | RTM recent features span two dates with no age column | Minor; revisit in Stage 4 | Stage 2 review |
| 30 | Not built from the Stage 2 prompt: rainfall and cloud variables, state holidays and festival or monsoon flags, floor share, spread history beyond one lag, curve slope and margin | Listed for Stage 4 feature work | Stage 2 review |
| 31 | Backtest issue time is fixed at 09:00 IST and rests on the unobserved 16:00 D-1 publication assumption (gap on `available_at`) | If IEX publishes later than assumed, day-ahead scores are slightly optimistic | Stage 3 |
| 32 | Year-ahead backtest: only issues from 2024 on are scored and most year-ahead targets issued after December 2025 have no outcome yet; few independent months | Year-ahead level errors rest on a small sample; treat as indicative | Stage 3 |
| 33 | The leakage audit re-issues a sample of issue times (not every one) per market and horizon | A leak that appears only on unsampled dates would be missed; the feature-level leakage test covers the function itself | Stage 3 |
| 34 | Baseline P10 and P90 are empirical error quantiles by lead bucket and time-of-day group; not conditioned on season or price level | Baseline intervals are miscalibrated in the evening peak; Stage 4 models are judged on pinball loss against it | Stage 3 |
| 35 | No area-price models: the Stage 4 area work (split probability and spread per bid area) cannot be built without area price history | Only the national MCP is forecast; areas are absent from every output | Stage 4 |
| 36 | The linear model's P10 and P90 come from its in-sample residuals | Its intervals are somewhat too narrow; the backtest coverage figure shows by how much | Stage 4 |
| 37 | Weather forecast features start in 2024 (humidity, radiation, wind) and curve features are absent; models trained on windows before that see them as missing | Early backtest months rely on price and calendar features | Stage 4 |
| 38 | Hyperparameters of the LightGBM and linear models are fixed defaults, not tuned | Accuracy is a floor, not a ceiling; tuning must be done inside the rolling backtest to stay honest | Stage 4 |
| 39 | Closed in Stage 6: fitted models are stored in the database (`model_artifact`) | | Stage 4 |
| 40 | LightGBM intervals are calibrated on its own recent training issues; after that step week-ahead P10 to P90 coverage is 78% and day-ahead solar hours 79 to 80% against a nominal 80% | Slightly narrow at week-ahead; the other models are not calibrated | Stage 4 |
| 41 | Week-ahead: the trained models beat the baseline clearly only at leads of two and three days; at leads of four to seven days they are level with or behind the seasonal naive. The week-ahead backtest covers 24 months (from December 2024), not the 35 months of day-ahead, and has no spread variant | Week-ahead beyond three days is no better than repeating last week | Stage 4 |
| 42 | State data covers one month (October 2026), so no relation between state balance and price can be fitted (`fit_balance_price` refuses) and there is no capacity-addition pipeline | Scenarios are fixed shifts of supply or demand (plus or minus 10% of cleared volume), not projections of what will be built; the "next-year supply scenario" of the brief is not delivered | Stage 5 |
| 43 | Scenario price effects rest on the stored clearing curves: 576 blocks from a few winter days | Ratios for other seasons fall back to the available ones; treat scenario prices as indicative | Stage 5 |
| 44 | The long-horizon backtest scores the seasonal curve alone; the fade from the week-ahead issue applied in production is not backtested | Days 2 to 8 of a month-ahead issue may differ slightly from the backtested behaviour | Stage 5 |
| 45 | The scheduled workflows have never run on GitHub: no database or secrets exist there, and raw files are local (the Blob store is not set up) | Operations are shown only by local runs; "seven consecutive unattended days" has not been demonstrated | Stage 6 |
| 46 | The cycle's re-backtest of 730 days takes hours on four cores | It may exceed the six-hour limit of a hosted GitHub runner; reduce `cycle_backtest_days` or run the cycle on the Mac mini | Stage 6 |
| 47 | `ops/launchd/` plists and `install.sh` are untested | To be tried when the runner moves | Stage 6 |
| 48 | Email alerts were exercised only against a stub SMTP server in tests; no real mailbox is configured | Alerts appear in the `alert` table and on the web page until `SMTP_URL` is set | Stage 6 |
| 49 | The web app is not deployed; the Vercel project, Neon database and Blob store do not exist yet (user deferred) | The site runs only on the build machine | Stage 7 |
| 50 | The area selector lists only the national price, and the state balance table shows one month | No area data, one monthly report | Stage 7 |
| 51 | No clean rebuild into a fresh Neon branch was done (no Neon); the restore test rebuilds a database from a dump locally | Acceptance step of Stage 7 partly met | Stage 7 |
| 52 | The champion is looked up as of now, not as of the issue time | A catch-up issue up to three days back can use a champion promoted in between | Stage 6 review |
| 53 | The leakage audit refits on a shorter window than the scored backtest and covers the backtest path only (not the week-ahead join or scenarios in `forecast.issue`) | A leak specific to those would not be caught by the audit | Stage 6 review |
| 54 | An issue whose features cannot be built is skipped in backtest and training (counted in the report); promotion does not check the skipped count | A gap in `market_rule` would shrink the evaluation silently | Stage 6 review |
| 55 | No tests for: CLI commands beyond `--help`, `compare.write`, `ensemble.combine`, the email sender, web queries and routes; the zero-shift re-clearing check on real curves was done by hand | Regressions there would not be caught by the suite | Stage 7 review |
| 56 | The append-only trigger does not stop the table owner; model artifacts are pickles with an integrity digest only | Use a separate non-owner role for jobs before production | Stage 7 review |
| 57 | Workflows share one concurrency group; GitHub drops older pending runs in a group | A scheduled ingest can be skipped behind a long cycle; the daily job makes up three days | Stage 6 review |
| 58 | The first real issues (12 December 2026) were written after the results for 13 December were published | They are excluded from accuracy figures by the written-before-outcome rule; they remain in the table | Stage 6 |
| 59 | The review of stages 4 to 7 was done by a model of the same family as the builder | A second-family review is owed (rule 15) | Stage 7 |
| 60 | The hosted Neon database is a one-off copy made on 2026-12-12 (weather: last three days only); no scheduled job writes to it yet, and the full weather history does not fit the free plan | The site goes stale until the workflows run against Neon; the engine's full data is still only in the build container | Stage 7 |
| 61 | The Vercel project is not linked to Git; a red CI therefore does not yet block a production deployment | Link the repository (root `web`) after the branch is merged | Stage 7 |
| 62 | The Neon owner connection string and the `iexf_web` password passed through the build session's tool records when the site was connected (user approved) | Reset both in Neon and update `DATABASE_URL_READONLY` when convenient | Stage 7 |
| 63 | The Neon database is in us-east-1, not Singapore | Pages are slower from India; region cannot be changed without recreating the database | Stage 7 |
| 64 | The members of `long_ensemble` were chosen after seeing the backtest window it is scored on | Its figures on 2024-03-16 to 2026-12-01 are mildly flattering; the next cycle's issues are the first clean test | Stage 5 |
| 65 | Long-horizon bands are too narrow: P10 to P90 coverage at year-ahead is 49% (`lgbm_long`), 56% (`long_ensemble`), 64% (`seasonal_curve`) against a target of 80%; at month-ahead 67 to 72%. The held-out groups of `lgbm_long` are interleaved issues 15 days apart, which understates a real year-ahead error | Widen by calibrating on contiguous blocks of issues, as done for day-ahead LightGBM; until then quote long-horizon bands as indicative | Stage 5 |
| 66 | `ridge_long` loses to the seasonal naive at year-ahead (relative MAE 1.275 DAM, 1.285 GDAM) | Kept as a reported competitor only | Stage 5 |
