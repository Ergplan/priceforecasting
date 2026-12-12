import BandChart, { type ChartPoint } from "@/components/BandChart";
import IssueHead from "@/components/IssueHead";
import { bands, latestActualDay, type Issue } from "@/lib/queries";
import { blockStart, mean, perKwh, rupees, shortDate, tracking, type Horizon, type Market } from "@/lib/shape";

interface Props { market: Market; horizon: Horizon; area: string; issue: Issue | null; title: string }

/** One market, one issue: the 96-block band against the outcome (or the latest published day). */
export default async function MarketDay({ market, horizon, area, issue, title }: Props) {
  if (!issue) {
    return <section className="card"><IssueHead title={title} market={market} horizon={horizon} area={area} issue={null} /></section>;
  }
  const data = await bands(market, horizon, issue.issue_time, "base", area);
  const scored = tracking(data);
  const single = issue.first_date === issue.last_date;
  const hindsight = data.some((r) => r.actual !== null && r.live === false);
  // Before the outcome is published, a single-day view shows the latest published day for context.
  const previous = scored.n === 0 && single && area === "MKT" ? await latestActualDay(market, issue.first_date) : [];
  const prevByBlock = new Map(previous.map((r) => [r.block, r.price]));
  const refLabel = scored.n > 0 ? "Actual" : previous.length > 0 ? `Actual ${shortDate(previous[0].delivery_date)}` : null;
  const points: ChartPoint[] = data.map((r) => ({
    label: `${shortDate(r.delivery_date)}, ${blockStart(r.block)}`,
    p10: r.p10, p50: r.p50, p90: r.p90,
    ref: scored.n > 0 ? r.actual : (prevByBlock.get(r.block) ?? null),
  }));
  const xTicks = single
    ? [1, 13, 25, 37, 49, 61, 73, 85].map((b) => ({ index: b - 1, label: blockStart(b) }))
    : data.flatMap((r, i) => (r.block === 49 ? [{ index: i, label: shortDate(r.delivery_date) }] : []));
  const avg = mean(data.map((r) => r.p50));
  const peak = data.reduce((a, r) => (r.p50 > a.p50 ? r : a), data[0]);
  const low = data.reduce((a, r) => (r.p50 < a.p50 ? r : a), data[0]);
  return (
    <section className="card">
      <IssueHead title={title} market={market} horizon={horizon} area={area} issue={issue} />
      {data.length === 0 ? <div className="empty">This issue has no rows for the selected area.</div> : (
        <>
          <div className="tiles">
            <div className="tile"><div className="k">Average P50</div><div className="v">{rupees(avg)}</div><div className="n">Rs/MWh · Rs {perKwh(avg)}/kWh</div></div>
            <div className="tile"><div className="k">Highest P50</div><div className="v">{rupees(peak.p50)}</div><div className="n">{single ? "" : `${shortDate(peak.delivery_date)}, `}{blockStart(peak.block)}</div></div>
            <div className="tile"><div className="k">Lowest P50</div><div className="v">{rupees(low.p50)}</div><div className="n">{single ? "" : `${shortDate(low.delivery_date)}, `}{blockStart(low.block)}</div></div>
            {scored.n > 0 && hindsight && (
              <div className="tile"><div className="k">Not a live forecast</div><div className="n">This issue was written after the outcome was published (built only from data available at the issue time). It is not counted in the accuracy figures.</div></div>
            )}
            {scored.n > 0 && !hindsight && (
              <>
                <div className="tile"><div className="k">Realised error (MAE)</div><div className="v">{rupees(scored.mae)}</div><div className="n">over {scored.n} published blocks</div></div>
                <div className="tile"><div className="k">Inside P10 to P90</div><div className="v">{((scored.coverage ?? 0) * 100).toFixed(0)}%</div><div className="n">target 80%</div></div>
              </>
            )}
          </div>
          <BandChart points={points} refLabel={refLabel} xTicks={xTicks} ariaLabel={`${market} ${title} forecast by 15-minute block`} />
        </>
      )}
    </section>
  );
}
