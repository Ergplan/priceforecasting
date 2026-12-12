import Filters from "@/components/Filters";
import MarketDay from "@/components/MarketDay";
import { areaOptions, issueOptions, one, pick, type Search } from "@/lib/page";
import { bands } from "@/lib/queries";
import { byDay, MARKETS, rupees, shortDate } from "@/lib/shape";

export const dynamic = "force-dynamic";

export default async function Week({ searchParams }: { searchParams: Search }) {
  const q = await searchParams;
  const s = await pick(one(q.market), "week_ahead", one(q.issue), one(q.area));
  const days = s.issue ? byDay(await bands(s.market, "week_ahead", s.issue.issue_time, "base", s.area)) : [];
  return (
    <>
      <h1>Week ahead</h1>
      <p className="sub">Delivery days two to eight days after the issue, 96 blocks each, Rs/MWh.</p>
      <Filters controls={[
        { name: "market", label: "Market", value: s.market, options: MARKETS.map((m) => ({ value: m, label: m })) },
        { name: "area", label: "Area", value: s.area, options: await areaOptions() },
        { name: "issue", label: "Issue", value: s.issue?.issue_time ?? "", options: issueOptions(s.available) },
      ]} />
      <MarketDay market={s.market} horizon="week_ahead" area={s.area} issue={s.issue} title={`${s.market} week ahead`} />
      {days.length > 0 && (
        <section className="card">
          <h2>Daily averages</h2>
          <p className="sub">Mean of the block quantiles for each delivery day. The actual appears once all blocks are published.</p>
          <div className="scroll">
            <table>
              <thead><tr><th>Delivery day</th><th>P10</th><th>P50</th><th>P90</th><th>Actual</th><th>Blocks</th></tr></thead>
              <tbody>
                {days.map((d) => (
                  <tr key={d.delivery_date}><td>{shortDate(d.delivery_date)}</td><td>{rupees(d.p10)}</td><td>{rupees(d.p50)}</td><td>{rupees(d.p90)}</td><td>{rupees(d.actual)}</td><td>{d.blocks}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </>
  );
}
