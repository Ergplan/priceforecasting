import Filters from "@/components/Filters";
import MarketDay from "@/components/MarketDay";
import { areaOptions, issueOptions, one, pick, type Search } from "@/lib/page";

export const dynamic = "force-dynamic";

export default async function DayAhead({ searchParams }: { searchParams: Search }) {
  const q = await searchParams;
  const area = one(q.area);
  const dam = await pick("DAM", "day_ahead", one(q.issue), area);
  // The daily job issues both markets at the same time; GDAM follows the DAM issue when it has one.
  const gdamAll = await pick("GDAM", "day_ahead", undefined, dam.area);
  const gdamIssue = gdamAll.available.find((i) => i.issue_time === dam.issue?.issue_time) ?? (one(q.issue) ? null : gdamAll.issue);
  return (
    <>
      <h1>Day ahead</h1>
      <p className="sub">96 fifteen-minute blocks, Rs/MWh, IST. Before the outcome is published, the orange line is the latest published day.</p>
      <Filters controls={[
        { name: "area", label: "Area", value: dam.area, options: await areaOptions() },
        { name: "issue", label: "Issue", value: dam.issue?.issue_time ?? "", options: issueOptions(dam.available) },
      ]} />
      <MarketDay market="DAM" horizon="day_ahead" area={dam.area} issue={dam.issue} title="DAM" />
      <MarketDay market="GDAM" horizon="day_ahead" area={dam.area} issue={gdamIssue} title="GDAM" />
    </>
  );
}
