# Stage 5 report: month-ahead and year-ahead

Date: 2026-12-12.

## What was built

- `models/seasonal_curve.py`: the price level of the last 28 days, de-seasonalised with a month index, carried forward and multiplied by a seasonal shape (block profile by season and day type from the last 365 days, blended with the last 28 days). Three parameters are chosen by grid search on training issues only. P10 and P90 come from the model's own past ratio errors by lead month.
- `models/reclear.py` and `forecast/scenario.py`: sensitivity scenarios priced by re-clearing stored IEX demand and supply curves after shifting supply or demand by 10% of cleared volume; the price ratios by season, day type and time of day are stored with each issue (`scenario_effect`).
- Long-horizon issues take the newest week-ahead issue's values for delivery days 2 to 8; the ratio between the two medians over days 6 to 8 is applied to the curve on the days after and decays with a seven-day constant, so the curve joins the week-ahead without a step. Those rows carry the seasonal-curve model version.
- Feature group `price_profile` in `features.build`; migration 006.

## Results (out of sample, 66 issues on the 1st and 16th, 2024-03-16 to 2026-12-01, Rs/MWh)

| Market | Horizon | Model | MAE | Baseline MAE | Relative MAE | Coverage |
|---|---|---|---|---|---|---|
| DAM | Month ahead | Seasonal curve | 1,313 | 1,480 | 0.887 | 72.3% |
| GDAM | Month ahead | Seasonal curve | 1,242 | 1,468 | 0.846 | 73.6% |
| DAM | Year ahead | Seasonal curve | 1,565 | 1,569 | 0.997 | 63.5% |
| GDAM | Year ahead | Seasonal curve | 1,508 | 1,528 | 0.987 | 64.7% |

Monthly average price error at month-ahead (first lead month): DAM Rs 683/MWh (15.5%) against Rs 898 for the baseline; GDAM Rs 596 (12.4%) against Rs 890.

**Month ahead: the seasonal curve is a real improvement (11 to 15% lower error). Year ahead: it is level with the baseline** (0.3% and 1.3% better, which is not a meaningful difference on 66 overlapping issues), and its intervals are too narrow (64% coverage against the baseline's 77%). By season the DAM year-ahead curve is better in the monsoon and post-monsoon (0.96, 0.93) and worse in summer and winter (1.12, 1.02). It was promoted because the rule is "beats the baseline on the primary metric" and because it gives the season by time-of-day structure the brief asks for, but the year-ahead numbers should be read as "about as good as last year's same month, scaled".

Leakage audit passed for all eight runs (two to four sampled issues each). Champions: seasonal curve for both markets and both long horizons.

**Re-clearing check.** Re-clearing the stored curves with no shift reproduces the published price with a mean absolute difference of Rs 263/MWh for DAM and Rs 444/MWh for GDAM (288 blocks each, 10 to 12 December 2026). The curves are stored in price buckets, which sets this floor. This was a one-off check on the real data, not an automated test, and no tolerance was carried over from Stage 1.

**Scenario effects** from those curves. They rest on three delivery days in all (10 to 12 December; two weekdays and a Saturday), so on two days for the weekday cells that passed the minimum of 40 blocks: 10% more demand or 10% less supply raises the price by about 3 to 4% on average (DAM), up to 9% at night for GDAM; 10% more supply or less demand lowers it by about 4%. In evening-peak blocks at or near the cap there is little or no effect.

## Addendum, 2026-12-13: three more long-horizon competitors, and wider bands

Added at the user's request: `lgbm_long`, `ridge_long` and `long_ensemble` (quantile average of `seasonal_curve` and `lgbm_long`). Out of sample, 66 issues from 2024-03-16 to 2026-12-01, same rows for every model except `ridge_long` at month-ahead (60 issues; it does not fit on the earliest). Leakage audit passed on 5 issues per model. Coverage target is 80%; "before" is the coverage with the bands as first built (2026-12-12).

| Market | Horizon | Model | MAE | Naive MAE | Relative MAE | Coverage | Before |
|---|---|---|---|---|---|---|---|
| DAM | Year ahead | Long ensemble | 1,509 | 1,570 | 0.961 | 75.8% | 55.8% |
| DAM | Year ahead | LightGBM long | 1,512 | 1,570 | 0.964 | 77.8% | 48.6% |
| DAM | Year ahead | Seasonal curve | 1,565 | 1,570 | 0.997 | 71.3% | 63.5% |
| DAM | Year ahead | Ridge long | 2,001 | 1,570 | 1.275 | 74.0% | 53.8% |
| GDAM | Year ahead | Long ensemble | 1,463 | 1,527 | 0.958 | 77.4% | 56.0% |
| GDAM | Year ahead | LightGBM long | 1,492 | 1,527 | 0.977 | 77.1% | 46.0% |
| GDAM | Year ahead | Seasonal curve | 1,508 | 1,527 | 0.987 | 73.2% | 64.7% |
| GDAM | Year ahead | Ridge long | 1,963 | 1,527 | 1.285 | 73.7% | 51.9% |
| DAM | Month ahead | LightGBM long | 1,219 | 1,480 | 0.823 | 83.6% | 66.8% |
| DAM | Month ahead | Long ensemble | 1,232 | 1,480 | 0.832 | 82.7% | 69.3% |
| DAM | Month ahead | Seasonal curve | 1,313 | 1,480 | 0.887 | 79.2% | 72.3% |
| DAM | Month ahead | Ridge long | 1,513 | 1,505 | 1.006 | 85.6% | 62.2% |
| GDAM | Month ahead | Long ensemble | 1,185 | 1,468 | 0.807 | 83.4% | 68.7% |
| GDAM | Month ahead | LightGBM long | 1,190 | 1,468 | 0.811 | 83.8% | 64.4% |
| GDAM | Month ahead | Seasonal curve | 1,242 | 1,468 | 0.846 | 80.2% | 73.6% |
| GDAM | Month ahead | Ridge long | 1,412 | 1,480 | 0.954 | 85.2% | 62.7% |

Seasonal-naive coverage: 75.5% and 74.3% at year-ahead, 81.1% and 80.1% at month-ahead.

- **How the bands were fixed.** The first bands were quantiles of errors on training issues whose delivery days overlapped the days the model was fitted on, which understates a real forecast error. Now each model's errors are measured on replayed past forecasts (fit on what was public at a cut date, score the issues after it), and the band is widened by what the band of older issues missed on newer ones. The median forecasts did not change.
- At year-ahead the ensemble's summed pinball loss over P10, P50 and P90 is now better than the seasonal curve's (DAM 1,597 against 1,617; GDAM 1,546 against 1,570).
- Year-ahead coverage is still a few points under 80%, and in a trial run for DAM it was 55 to 63% for issues made in 2026 for every model including the baseline (KNOWN-GAPS 65).
- The ensemble's members were chosen after a first run on this same window (`ridge_long` was dropped), so its figures are mildly flattering (KNOWN-GAPS 64).
- Champions after this run: `long_ensemble` for month-ahead and year-ahead in both markets.

## Deviations from the stage prompt, stated plainly

1. **No state-wise demand and supply scenario model and no next-year supply scenario.** State data covered one month when this stage was built; ten monthly reports are loaded since 2026-12-13 (December 2025 and July 2026 missing), still one observation per state and month, and there is no capacity-addition data. `fit_balance_price` refuses to fit below 24 months. What is delivered instead are fixed sensitivity cases, labelled as such in the data, the exports and the web app.
2. Scenario prices exist only for blocks whose season, day type and time of day have a re-cleared effect: winter weekdays (about 15% of a year-ahead issue). Other blocks have the base case only.
3. The join with the week-ahead issue is not part of the backtest (KNOWN-GAPS 44). The curve's P10 and P90 come from errors on the same training issues its parameters were tuned on, which is one reason the year-ahead intervals are too narrow.
4. Area premiums are not built (no area data).

## What would improve this most

The 12 Grid-India monthly reports (the user has them; they could not be read from the laptop from this session) and the clearing-curve backfill (on hold pending the user's confirmation). With both, scenario effects would cover all seasons and a state balance relation could be tested.
