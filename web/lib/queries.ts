import { rows } from "./db";
import type { BandRow, Horizon, Market } from "./shape";

export interface Issue {
  issue_time: string; // ISO with IST offset
  issue_label: string;
  model_version: string;
  family: string;
  degraded: boolean;
  first_date: string;
  last_date: string;
}

const IST = "Asia/Kolkata";

export async function issues(market: Market, horizon: Horizon, area = "MKT", limit = 30): Promise<Issue[]> {
  return rows<Issue>(
    `SELECT to_char(f.issue_time AT TIME ZONE '${IST}', 'YYYY-MM-DD"T"HH24:MI:SS"+05:30"') AS issue_time,
            to_char(f.issue_time AT TIME ZONE '${IST}', 'DD Mon YYYY HH24:MI') AS issue_label,
            min(f.model_version) AS model_version,
            min(v.family) AS family,
            bool_or(f.degraded_flag) AS degraded,
            to_char(min(f.delivery_date), 'YYYY-MM-DD') AS first_date,
            to_char(max(f.delivery_date), 'YYYY-MM-DD') AS last_date
       FROM forecast f JOIN model_version v ON v.id = f.model_version
      WHERE f.market = $1 AND f.horizon = $2 AND f.area = $4 AND f.scenario = 'base'
      GROUP BY f.issue_time ORDER BY f.issue_time DESC LIMIT $3`,
    [market, horizon, limit, area],
  );
}

/** One issue, one row per block, with the realised price where it has been published. */
export async function bands(market: Market, horizon: Horizon, issue: string, scenario = "base", area = "MKT"): Promise<BandRow[]> {
  return rows<BandRow>(
    `SELECT to_char(f.delivery_date, 'YYYY-MM-DD') AS delivery_date, f.block::int AS block,
            max(f.value) FILTER (WHERE f.quantile = 0.10)::float8 AS p10,
            max(f.value) FILTER (WHERE f.quantile = 0.50)::float8 AS p50,
            max(f.value) FILTER (WHERE f.quantile = 0.90)::float8 AS p90,
            max(a.price_rs_mwh)::float8 AS actual,
            coalesce(bool_and(f.created_at <= a.available_at), true) AS live
       FROM forecast f
       LEFT JOIN price_actual a
         ON a.market = f.market AND a.area = CASE WHEN f.area = 'MKT' THEN 'ALL' ELSE f.area END AND a.delivery_date = f.delivery_date AND a.block = f.block
      WHERE f.market = $1 AND f.horizon = $2 AND f.issue_time = $3::timestamptz
        AND f.area = $5 AND f.scenario = $4
      GROUP BY f.delivery_date, f.block ORDER BY f.delivery_date, f.block`,
    [market, horizon, issue, scenario, area],
  );
}

export interface ActualRow {
  delivery_date: string;
  block: number;
  price: number;
}

/** The most recent delivery day with published prices at or before `onOrBefore`. */
export async function latestActualDay(market: Market, onOrBefore: string): Promise<ActualRow[]> {
  return rows<ActualRow>(
    `SELECT to_char(delivery_date, 'YYYY-MM-DD') AS delivery_date, block::int AS block,
            price_rs_mwh::float8 AS price
       FROM price_actual
      WHERE market = $1 AND area = 'ALL' AND delivery_date = (
            SELECT max(delivery_date) FROM price_actual
             WHERE market = $1 AND area = 'ALL' AND delivery_date <= $2::date)
      ORDER BY block`,
    [market, onOrBefore],
  );
}

export interface MonthRow {
  month: string;
  p10: number;
  p50: number;
  p90: number;
  days: number;
}

/** Monthly means of the block quantiles of one long-horizon issue, base case. */
export async function monthly(market: Market, horizon: Horizon, issue: string, area = "MKT"): Promise<MonthRow[]> {
  return rows<MonthRow>(
    `SELECT to_char(date_trunc('month', delivery_date), 'YYYY-MM') AS month,
            avg(value) FILTER (WHERE quantile = 0.10)::float8 AS p10,
            avg(value) FILTER (WHERE quantile = 0.50)::float8 AS p50,
            avg(value) FILTER (WHERE quantile = 0.90)::float8 AS p90,
            count(DISTINCT delivery_date)::int AS days
       FROM forecast
      WHERE market = $1 AND horizon = $2 AND issue_time = $3::timestamptz AND area = $4
        AND scenario = 'base'
      GROUP BY 1 ORDER BY 1`,
    [market, horizon, issue, area],
  );
}

/** Daily means of the block quantiles, base case (for the month-ahead chart). */
export async function dailyMeans(market: Market, horizon: Horizon, issue: string, area = "MKT"): Promise<MonthRow[]> {
  return rows<MonthRow>(
    `SELECT to_char(delivery_date, 'YYYY-MM-DD') AS month,
            avg(value) FILTER (WHERE quantile = 0.10)::float8 AS p10,
            avg(value) FILTER (WHERE quantile = 0.50)::float8 AS p50,
            avg(value) FILTER (WHERE quantile = 0.90)::float8 AS p90,
            1 AS days
       FROM forecast
      WHERE market = $1 AND horizon = $2 AND issue_time = $3::timestamptz AND area = $4
        AND scenario = 'base'
      GROUP BY delivery_date ORDER BY delivery_date`,
    [market, horizon, issue, area],
  );
}

export interface ScenarioMonthRow {
  month: string;
  scenario: string;
  p50: number;
  base_p50: number;
  blocks: number;
}

/**
 * Scenario median against the base median over the same blocks. A scenario covers only the
 * blocks for which a re-cleared price effect exists, so it is never compared with the
 * base average of the whole month.
 */
export async function scenarioMonthly(market: Market, horizon: Horizon, issue: string, area = "MKT"): Promise<ScenarioMonthRow[]> {
  return rows<ScenarioMonthRow>(
    `SELECT to_char(date_trunc('month', s.delivery_date), 'YYYY-MM') AS month, s.scenario,
            avg(s.value)::float8 AS p50, avg(b.value)::float8 AS base_p50, count(*)::int AS blocks
       FROM forecast s JOIN forecast b
         ON b.issue_time = s.issue_time AND b.market = s.market AND b.area = s.area
        AND b.horizon = s.horizon AND b.delivery_date = s.delivery_date AND b.block = s.block
        AND b.quantile = s.quantile AND b.scenario = 'base'
      WHERE s.market = $1 AND s.horizon = $2 AND s.issue_time = $3::timestamptz AND s.area = $4
        AND s.scenario <> 'base' AND s.quantile = 0.50
      GROUP BY 1, 2 ORDER BY 1, 2`,
    [market, horizon, issue, area],
  );
}

export interface HourRow {
  month: string;
  hour: number;
  p50: number;
}

/** Month by hour of day: the seasonal price table (median forecast, base scenario). */
export async function monthHour(market: Market, horizon: Horizon, issue: string, area = "MKT"): Promise<HourRow[]> {
  return rows<HourRow>(
    `SELECT to_char(date_trunc('month', delivery_date), 'YYYY-MM') AS month,
            ((block - 1) / 4)::int AS hour, avg(value)::float8 AS p50
       FROM forecast
      WHERE market = $1 AND horizon = $2 AND issue_time = $3::timestamptz AND area = $4
        AND scenario = 'base' AND quantile = 0.50
      GROUP BY 1, 2 ORDER BY 1, 2`,
    [market, horizon, issue, area],
  );
}

export interface EffectRow {
  scenario: string;
  season: string;
  day_type: string;
  block_group: string;
  ratio: number;
  blocks: number;
}

export async function scenarioEffects(market: Market, issue: string): Promise<EffectRow[]> {
  return rows<EffectRow>(
    `SELECT scenario, season, day_type, block_group, ratio::float8 AS ratio, blocks::int AS blocks
       FROM scenario_effect WHERE market = $1 AND issue_time = $2::timestamptz
      ORDER BY scenario, season, day_type, block_group`,
    [market, issue],
  );
}

export interface BacktestRow {
  market: string;
  horizon: string;
  model: string;
  run_id: string;
  issues: number;
  first_issue: string;
  last_issue: string;
  mae: number | null;
  naive_mae: number | null;
  rmae: number | null;
  coverage: number | null;
  pinball_50: number | null;
  n: number | null;
  champion: boolean;
}

/** Latest out-of-sample backtest per market, horizon and model, with the baseline beside it. */
export async function backtests(): Promise<BacktestRow[]> {
  return rows<BacktestRow>(
    `WITH latest AS (
       SELECT DISTINCT ON (market, horizon, model) * FROM backtest_run
        ORDER BY market, horizon, model, created_at DESC),
     champ AS (
       SELECT DISTINCT ON (market, area, horizon) market, horizon, family FROM champion
        ORDER BY market, area, horizon, id DESC)
     SELECT r.market, r.horizon, r.model, r.run_id, r.issues,
            to_char(r.first_issue AT TIME ZONE '${IST}', 'YYYY-MM-DD') AS first_issue,
            to_char(r.last_issue AT TIME ZONE '${IST}', 'YYYY-MM-DD') AS last_issue,
            max(m.value) FILTER (WHERE m.metric = 'mae') AS mae,
            max(m.value) FILTER (WHERE m.metric = 'naive_mae') AS naive_mae,
            max(m.value) FILTER (WHERE m.metric = 'rmae') AS rmae,
            max(m.value) FILTER (WHERE m.metric = 'coverage_10_90') AS coverage,
            max(m.value) FILTER (WHERE m.metric = 'pinball_50') AS pinball_50,
            max(m.n) FILTER (WHERE m.metric = 'mae')::int AS n,
            coalesce(bool_or(c.family = r.model), false) AS champion
       FROM latest r
       LEFT JOIN backtest_metric m ON m.run_id = r.run_id AND m.lead = 'all' AND m.block_group = 'all'
       LEFT JOIN champ c ON c.market = r.market AND c.horizon = r.horizon
      GROUP BY r.market, r.horizon, r.model, r.run_id, r.issues, r.first_issue, r.last_issue
      ORDER BY r.market, r.horizon, rmae NULLS LAST`,
  );
}

export interface GroupRow {
  market: string;
  horizon: string;
  model: string;
  block_group: string;
  mae: number | null;
  rmae: number | null;
  coverage: number | null;
}

/** Champion accuracy by time-of-day band. */
export async function championByBand(): Promise<GroupRow[]> {
  return rows<GroupRow>(
    `WITH champ AS (
       SELECT DISTINCT ON (market, area, horizon) market, horizon, family, backtest_run_id FROM champion
        ORDER BY market, area, horizon, id DESC)
     SELECT c.market, c.horizon, c.family AS model, m.block_group,
            max(m.value) FILTER (WHERE m.metric = 'mae') AS mae,
            max(m.value) FILTER (WHERE m.metric = 'rmae') AS rmae,
            max(m.value) FILTER (WHERE m.metric = 'coverage_10_90') AS coverage
       FROM champ c JOIN backtest_metric m ON m.run_id = c.backtest_run_id AND m.lead = 'all'
      WHERE m.block_group <> 'all'
      GROUP BY c.market, c.horizon, c.family, m.block_group
      ORDER BY c.market, c.horizon, m.block_group`,
  );
}

export interface LiveRow {
  market: string;
  delivery_date: string;
  mae: number;
  naive_mae: number;
  coverage: number;
  blocks: number;
}

/**
 * Realised day-ahead error of issued forecasts, per delivery day (latest issue per day),
 * with the seasonal naive (same block a week earlier) beside it. Only forecasts written
 * before their outcome was published are counted.
 */
export async function liveTracking(days = 30): Promise<LiveRow[]> {
  return rows<LiveRow>(
    `WITH last_issue AS (
       SELECT market, delivery_date, max(issue_time) AS issue_time FROM forecast
        WHERE horizon = 'day_ahead' AND area = 'MKT' AND scenario = 'base'
        GROUP BY market, delivery_date),
     wide AS (
       SELECT f.market, f.delivery_date, f.block,
              max(f.value) FILTER (WHERE f.quantile = 0.10) AS p10,
              max(f.value) FILTER (WHERE f.quantile = 0.50) AS p50,
              max(f.value) FILTER (WHERE f.quantile = 0.90) AS p90,
              max(f.created_at) AS created_at
         FROM forecast f JOIN last_issue l USING (market, delivery_date, issue_time)
        WHERE f.horizon = 'day_ahead' AND f.area = 'MKT' AND f.scenario = 'base'
        GROUP BY f.market, f.delivery_date, f.block)
     SELECT w.market, to_char(w.delivery_date, 'YYYY-MM-DD') AS delivery_date,
            avg(abs(w.p50 - a.price_rs_mwh))::float8 AS mae,
            avg(abs(n.price_rs_mwh - a.price_rs_mwh))::float8 AS naive_mae,
            avg((a.price_rs_mwh BETWEEN w.p10 AND w.p90)::int)::float8 AS coverage,
            count(*)::int AS blocks
       FROM wide w JOIN price_actual a
         ON a.market = w.market AND a.area = 'ALL' AND a.delivery_date = w.delivery_date AND a.block = w.block
        AND w.created_at <= a.available_at
       JOIN price_actual n
         ON n.market = w.market AND n.area = 'ALL' AND n.block = w.block AND n.delivery_date = w.delivery_date - 7
      GROUP BY w.market, w.delivery_date
      ORDER BY w.delivery_date DESC, w.market LIMIT $1`,
    [days * 2],
  );
}

export interface ChampionRow {
  market: string;
  horizon: string;
  family: string;
  value: number;
  baseline_value: number;
  primary_metric: string;
  reason: string;
  promoted_at: string;
}

export async function championLog(): Promise<ChampionRow[]> {
  return rows<ChampionRow>(
    `SELECT market, horizon, family, value, baseline_value, primary_metric, reason,
            to_char(promoted_at AT TIME ZONE '${IST}', 'DD Mon YYYY HH24:MI') AS promoted_at
       FROM champion ORDER BY id DESC LIMIT 40`,
  );
}

export interface Health {
  prices: { market: string; last_date: string; age_days: number }[];
  weather: { last_valid: string | null };
  issues: { market: string; horizon: string; last_issue: string; age_hours: number; degraded: boolean }[];
  jobs: { job: string; started_at: string; finished_at: string; ok: boolean; summary: string }[];
  alerts: { raised_at: string; kind: string; subject: string; emailed: boolean }[];
}

export async function health(): Promise<Health> {
  const [prices, weather, lastIssues, jobs, alerts] = await Promise.all([
    rows<Health["prices"][number]>(
      `SELECT market, to_char(max(delivery_date), 'YYYY-MM-DD') AS last_date,
              ((now() AT TIME ZONE '${IST}')::date - max(delivery_date))::int - CASE WHEN market = 'RTM' THEN 1 ELSE 0 END AS age_days
         FROM price_actual WHERE area = 'ALL' GROUP BY market ORDER BY market`,
    ),
    rows<{ last_valid: string | null }>(
      `SELECT to_char(max(valid_time) AT TIME ZONE '${IST}', 'YYYY-MM-DD HH24:MI') AS last_valid
         FROM weather WHERE lead_days = 0`,
    ),
    rows<Health["issues"][number]>(
      `WITH last AS (
         SELECT market, horizon, max(issue_time) AS issue_time FROM forecast
          WHERE area = 'MKT' AND scenario = 'base' GROUP BY market, horizon)
       SELECT l.market, l.horizon,
              to_char(l.issue_time AT TIME ZONE '${IST}', 'DD Mon YYYY HH24:MI') AS last_issue,
              round(extract(epoch FROM now() - l.issue_time) / 3600)::int AS age_hours,
              (SELECT bool_or(f.degraded_flag) FROM forecast f
                WHERE f.market = l.market AND f.horizon = l.horizon AND f.issue_time = l.issue_time
                  AND f.area = 'MKT' AND f.scenario = 'base') AS degraded
         FROM last l ORDER BY l.market, l.horizon`,
    ),
    rows<Health["jobs"][number]>(
      `SELECT job, to_char(started_at AT TIME ZONE '${IST}', 'DD Mon HH24:MI') AS started_at,
              to_char(finished_at AT TIME ZONE '${IST}', 'DD Mon HH24:MI') AS finished_at, ok,
              left(summary::text, 300) AS summary
         FROM job_run ORDER BY id DESC LIMIT 20`,
    ),
    rows<Health["alerts"][number]>(
      `SELECT to_char(raised_at AT TIME ZONE '${IST}', 'DD Mon HH24:MI') AS raised_at, kind, subject, emailed
         FROM alert ORDER BY id DESC LIMIT 20`,
    ),
  ]);
  return { prices, weather: weather[0] ?? { last_valid: null }, issues: lastIssues, jobs, alerts };
}

export interface ExportRow {
  scenario: string;
  delivery_date: string;
  block: number;
  p10: number;
  p50: number;
  p90: number;
  model_version: string;
  data_snapshot_id: string;
  degraded: boolean;
}

export async function exportRows(market: Market, horizon: Horizon, issue: string, area = "MKT"): Promise<ExportRow[]> {
  return rows<ExportRow>(
    `SELECT scenario, to_char(delivery_date, 'YYYY-MM-DD') AS delivery_date, block::int AS block,
            max(value) FILTER (WHERE quantile = 0.10)::float8 AS p10,
            max(value) FILTER (WHERE quantile = 0.50)::float8 AS p50,
            max(value) FILTER (WHERE quantile = 0.90)::float8 AS p90,
            min(model_version) AS model_version, min(data_snapshot_id) AS data_snapshot_id,
            bool_or(degraded_flag) AS degraded
       FROM forecast
      WHERE market = $1 AND horizon = $2 AND issue_time = $3::timestamptz AND area = $4
      GROUP BY scenario, delivery_date, block ORDER BY scenario, delivery_date, block`,
    [market, horizon, issue, area],
  );
}

/** Areas that have at least one issued forecast. MKT is the national unconstrained price. */
export async function areas(): Promise<string[]> {
  const found = await rows<{ area: string }>(`SELECT DISTINCT area FROM model_version ORDER BY area`);
  const list = found.map((r) => r.area);
  return list.includes("MKT") ? ["MKT", ...list.filter((a) => a !== "MKT")] : ["MKT", ...list];
}

export interface ActualSeriesRow {
  delivery_date: string;
  block: number;
  price_rs_mwh: number;
  cleared_mw: number | null;
}

export async function actuals(market: string, area: string, from: string, to: string): Promise<ActualSeriesRow[]> {
  return rows<ActualSeriesRow>(
    `SELECT to_char(delivery_date, 'YYYY-MM-DD') AS delivery_date, block::int AS block,
            price_rs_mwh::float8 AS price_rs_mwh, cleared_mw::float8 AS cleared_mw
       FROM price_actual
      WHERE market = $1 AND area = $2 AND delivery_date BETWEEN $3::date AND $4::date
      ORDER BY delivery_date, block`,
    [market, area === "MKT" ? "ALL" : area, from, to],
  );
}

export interface VersionRow {
  id: string;
  market: string;
  area: string;
  horizon: string;
  family: string;
  trained_at: string;
  train_from: string | null;
  train_to: string | null;
  train_rows: number;
  code_commit: string | null;
}

export async function modelVersions(): Promise<VersionRow[]> {
  return rows<VersionRow>(
    `SELECT id, market, area, horizon, family,
            to_char(trained_at AT TIME ZONE 'Asia/Kolkata', 'YYYY-MM-DD HH24:MI') AS trained_at,
            to_char(train_from, 'YYYY-MM-DD') AS train_from, to_char(train_to, 'YYYY-MM-DD') AS train_to,
            train_rows::int AS train_rows, code_commit
       FROM model_version ORDER BY created_at DESC LIMIT 60`,
  );
}

export interface StateRow {
  state: string;
  region: string;
  month: string;
  energy_req_mu: number;
  energy_met_mu: number;
  shortage_pct: number;
  peak_demand_mw: number | null;
  peak_met_mw: number | null;
}

/** State demand and supply balance for the latest month on record. */
export async function stateBalance(): Promise<StateRow[]> {
  return rows<StateRow>(
    `SELECT state, region, to_char(month, 'Mon YYYY') AS month,
            energy_req_mu::float8 AS energy_req_mu, energy_met_mu::float8 AS energy_met_mu,
            (100 * (energy_req_mu - energy_met_mu) / nullif(energy_req_mu, 0))::float8 AS shortage_pct,
            peak_demand_mw::float8 AS peak_demand_mw, peak_met_mw::float8 AS peak_met_mw
       FROM state_month WHERE month = (SELECT max(month) FROM state_month)
      ORDER BY energy_req_mu DESC`,
  );
}

export interface CycleRow {
  id: number;
  finished_at: string;
  ok: boolean;
  summary: Record<string, unknown>;
}

export async function cycleRuns(limit = 10): Promise<CycleRow[]> {
  return rows<CycleRow>(
    `SELECT id::int AS id, to_char(finished_at AT TIME ZONE 'Asia/Kolkata', 'DD Mon YYYY HH24:MI') AS finished_at,
            ok, summary FROM job_run WHERE job = 'cycle' ORDER BY id DESC LIMIT $1`,
    [limit],
  );
}

export async function cycleRun(id: number): Promise<CycleRow | null> {
  const found = await rows<CycleRow>(
    `SELECT id::int AS id, to_char(finished_at AT TIME ZONE 'Asia/Kolkata', 'DD Mon YYYY HH24:MI') AS finished_at,
            ok, summary FROM job_run WHERE job = 'cycle' AND id = $1`,
    [id],
  );
  return found[0] ?? null;
}
