import type { Issue } from "@/lib/queries";
import type { Horizon, Market } from "@/lib/shape";

interface Props { title: string; market: Market; horizon: Horizon; area: string; issue: Issue | null }

export default function IssueHead({ title, market, horizon, area, issue }: Props) {
  const query = issue
    ? `market=${market}&area=${area}&horizon=${horizon}&issue=${encodeURIComponent(issue.issue_time)}`
    : "";
  return (
    <div className="card-head">
      <div>
        <h2>{title}</h2>
        {issue ? (
          <p className="sub">
            Issued {issue.issue_label} IST · model {issue.family} · delivery {issue.first_date}
            {issue.last_date !== issue.first_date ? ` to ${issue.last_date}` : ""}{" "}
            {issue.degraded && <span className="flag bad">▲ Degraded: an input was missing</span>}
          </p>
        ) : (
          <p className="sub">No forecast has been issued for this market and horizon.</p>
        )}
      </div>
      {issue && (
        <div className="actions">
          <a className="button" href={`/api/export?${query}&format=csv`}>CSV</a>
          <a className="button" href={`/api/export?${query}&format=xlsx`}>Excel</a>
        </div>
      )}
    </div>
  );
}
