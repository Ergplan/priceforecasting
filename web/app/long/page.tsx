import BandChart, { type ChartPoint } from "@/components/BandChart";
import Filters from "@/components/Filters";
import IssueHead from "@/components/IssueHead";
import { areaOptions, issueOptions, one, pick, type Search } from "@/lib/page";
import { bands, dailyMeans, monthHour, monthly, scenarioEffects, scenarioMonthly, stateBalance } from "@/lib/queries";
import { blockStart, HORIZON_LABEL, MARKETS, perKwh, pickDay, RAMP, rampStep, rupees, shortDate, type Horizon } from "@/lib/shape";

export const dynamic = "force-dynamic";

export default async function Long({ searchParams }: { searchParams: Search }) {
  const q = await searchParams;
  const horizon: Horizon = one(q.horizon) === "year_ahead" ? "year_ahead" : "month_ahead";
  const s = await pick(one(q.market), horizon, one(q.issue), one(q.area));
  const issue = s.issue;
  const [base, scen, hours, effects, states] = issue
    ? await Promise.all([
        monthly(s.market, horizon, issue.issue_time, s.area),
        scenarioMonthly(s.market, horizon, issue.issue_time, s.area),
        monthHour(s.market, horizon, issue.issue_time, s.area),
        scenarioEffects(s.market, issue.issue_time),
        stateBalance(),
      ])
    : [[], [], [], [], []];
  const series = issue && horizon === "month_ahead" ? await dailyMeans(s.market, horizon, issue.issue_time, s.area) : base;
  const daily = horizon === "month_ahead";
  // Month ahead is issued for every 15-minute block; show the blocks, not only daily means.
  const blocks = issue && daily ? await bands(s.market, horizon, issue.issue_time, "base", s.area) : [];
  const days = [...new Set(blocks.map((r) => r.delivery_date))];
  const day = pickDay(days, one(q.day));
  const dayBlocks = blocks.filter((r) => r.delivery_date === day);
  const blockPoint = (r: (typeof blocks)[number]): ChartPoint => ({
    label: `${shortDate(r.delivery_date)}, ${blockStart(r.block)} to ${blockStart(r.block === 96 ? 1 : r.block + 1)}`,
    p10: r.p10, p50: r.p50, p90: r.p90, ref: null,
  });
  const scenarios = [...new Set(scen.map((m) => m.scenario))].sort();
  const scenMonths = [...new Set(scen.map((m) => m.month))].sort();
  const monthKeys = base.map((m) => m.month);
  const cell = (month: string, scenario: string) => scen.find((m) => m.month === month && m.scenario === scenario);
  const lo = Math.min(...hours.map((h) => h.p50));
  const hi = Math.max(...hours.map((h) => h.p50));
  return (
    <>
      <h1>{HORIZON_LABEL[horizon]}</h1>
      <p className="sub">Seasonal price curve: monthly level by time of day, with supply and demand sensitivity cases. Rs/MWh.</p>
      <Filters controls={[
        { name: "horizon", label: "Horizon", value: horizon, options: [{ value: "month_ahead", label: "Month ahead" }, { value: "year_ahead", label: "Year ahead" }] },
        { name: "market", label: "Market", value: s.market, options: MARKETS.map((m) => ({ value: m, label: m })) },
        { name: "area", label: "Area", value: s.area, options: await areaOptions() },
        { name: "issue", label: "Issue", value: issue?.issue_time ?? "", options: issueOptions(s.available) },
        ...(daily && day ? [{ name: "day", label: "Day (15-minute view)", value: day, options: days.map((d) => ({ value: d, label: shortDate(d) })) }] : []),
      ]} />
      <section className="card">
        <IssueHead title={`${s.market} ${horizon === "month_ahead" ? "daily" : "monthly"} average price`} market={s.market} horizon={horizon} area={s.area} issue={issue} />
        {base.length > 0 && (
          <>
            <BandChart
              points={series.map((m) => ({ label: daily ? shortDate(m.month) : `${shortDate(m.month)} (${m.days} days)`, p10: m.p10, p50: m.p50, p90: m.p90, ref: null }))}
              refLabel={null} markers={!daily}
              xTicks={series.map((m, i) => ({ index: i, label: shortDate(m.month) })).filter((_, i) => (daily ? i % 5 === 0 : series.length <= 8 || i % 2 === 0))}
              ariaLabel={`${s.market} ${HORIZON_LABEL[horizon]} average price forecast`}
            />
            <p className="note">Each value is the mean over the period of the block-level quantile, so the range describes a typical block, not the uncertainty of the average itself.</p>
          </>
        )}
      </section>
      {blocks.length > 0 && day && (
        <section className="card">
          <h2>Every 15-minute block</h2>
          <p className="sub">The month-ahead forecast is made for each of the {blocks.length.toLocaleString("en-IN")} blocks ({days.length} days × 96), base case, Rs/MWh, IST. The CSV and Excel buttons above download every block with P10, P50 and P90.</p>
          <BandChart
            points={blocks.map(blockPoint)}
            refLabel={null}
            xTicks={blocks.flatMap((r, i) => (r.block === 1 && days.indexOf(r.delivery_date) % 5 === 0 ? [{ index: i, label: shortDate(r.delivery_date) }] : []))}
            ariaLabel={`${s.market} month-ahead forecast for every 15-minute block`}
          />
          <h2 style={{ marginTop: 24 }}>{shortDate(day)}: 96 blocks</h2>
          <p className="sub">Choose another day with the Day filter above. &ldquo;Show as table&rdquo; lists the 96 values.</p>
          <BandChart
            points={dayBlocks.map(blockPoint)}
            refLabel={null}
            xTicks={[1, 13, 25, 37, 49, 61, 73, 85].map((b) => ({ index: b - 1, label: blockStart(b) }))}
            ariaLabel={`${s.market} month-ahead forecast for ${day} by 15-minute block`}
          />
        </section>
      )}
      {scenarios.length > 0 && (
        <section className="card">
          <h2>Scenarios</h2>
          <p className="sub">Change in the median price against the base case, over the blocks for which a re-cleared effect exists. These are sensitivity cases (a fixed shift in supply or demand), not forecasts of what will be built.</p>
          <div className="scroll">
            <table>
              <thead><tr><th>Month</th>{scenarios.map((sc) => <th key={sc}>{sc.replaceAll("_", " ")}</th>)}<th>Base P50, same blocks</th><th>Blocks covered</th></tr></thead>
              <tbody>
                {scenMonths.map((m) => {
                  const first = cell(m, scenarios[0]);
                  const total = (base.find((b) => b.month === m)?.days ?? 0) * 96;
                  return (
                    <tr key={m}><td>{shortDate(m)}</td>
                      {scenarios.map((sc) => { const c = cell(m, sc); return <td key={sc}>{c ? `${c.p50 >= c.base_p50 ? "+" : "−"}${Math.abs((c.p50 / c.base_p50 - 1) * 100).toFixed(1)}%` : "–"}</td>; })}
                      <td>{rupees(first?.base_p50)}</td><td>{first ? `${first.blocks} of ${total}` : "–"}</td></tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <p className="note">Months without a row have no scenario: no stored clearing curves of that season were public when the issue was made, so no effect was derived. Scenarios are shown at P50.</p>
        </section>
      )}
      {hours.length > 0 && (
        <section className="card">
          <h2>Price by month and hour of day</h2>
          <p className="sub">Median forecast, base case, Rs/kWh. Columns are the hour starting, IST.</p>
          <div className="scroll">
            <table className="heat">
              <thead><tr><th>Month</th>{Array.from({ length: 24 }, (_, h) => <th key={h}>{String(h).padStart(2, "0")}</th>)}</tr></thead>
              <tbody>
                {monthKeys.map((m) => (
                  <tr key={m}>
                    <td className="l" style={{ textAlign: "left", fontSize: 13 }}>{shortDate(m)}</td>
                    {Array.from({ length: 24 }, (_, h) => {
                      const v = hours.find((r) => r.month === m && r.hour === h)?.p50;
                      if (v === undefined) return <td key={h}>–</td>;
                      const step = rampStep(v, lo, hi);
                      return <td key={h} title={`${shortDate(m)}, ${String(h).padStart(2, "0")}:00: Rs ${rupees(v)}/MWh`} style={{ background: RAMP[step], color: step >= 3 ? "#ffffff" : "#191919" }}>{perKwh(v)}</td>;
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="ramp">Rs {perKwh(lo)}/kWh {RAMP.map((c) => <i key={c} style={{ background: c }} />)} Rs {perKwh(hi)}/kWh</div>
        </section>
      )}
      {effects.length > 0 && (
        <section className="card">
          <h2>How the scenario effects were derived</h2>
          <p className="sub">Price ratio to base from re-clearing stored IEX demand and supply curves with the shift applied. Ratios rest on the number of blocks shown.</p>
          <div className="scroll tall">
            <table>
              <thead><tr><th>Scenario</th><th className="l">Season</th><th className="l">Day type</th><th className="l">Time of day</th><th>Price ratio</th><th>Blocks</th></tr></thead>
              <tbody>
                {effects.map((e, i) => (
                  <tr key={i}><td>{e.scenario.replaceAll("_", " ")}</td><td className="l">{e.season}</td><td className="l">{e.day_type}</td><td className="l">{e.block_group.replaceAll("_", " ")}</td><td>{e.ratio.toFixed(3)}</td><td>{e.blocks}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
      {states.length > 0 && (
        <section className="card">
          <h2>State demand and supply balance, {states[0].month}</h2>
          <p className="sub">Energy requirement and energy met by state, from the Grid-India monthly report (million units).</p>
          <div className="scroll tall">
            <table>
              <thead><tr><th>State</th><th className="l">Region</th><th>Requirement (MU)</th><th>Met (MU)</th><th>Shortage</th><th>Peak demand (MW)</th><th>Peak met (MW)</th></tr></thead>
              <tbody>
                {states.map((r) => (
                  <tr key={r.state}><td>{r.state}</td><td className="l">{r.region}</td><td>{rupees(r.energy_req_mu)}</td><td>{rupees(r.energy_met_mu)}</td><td>{r.shortage_pct.toFixed(2)}%</td><td>{rupees(r.peak_demand_mw)}</td><td>{rupees(r.peak_met_mw)}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </>
  );
}
