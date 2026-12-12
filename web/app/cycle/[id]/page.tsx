import { notFound } from "next/navigation";
import { championLog, cycleRun } from "@/lib/queries";
import { HORIZON_LABEL, type Horizon } from "@/lib/shape";

export const dynamic = "force-dynamic";

interface IssueLine { market?: string; horizon?: string; status?: string; family?: string; blocks?: number; degraded?: boolean; reasons?: string[]; why?: string }

/** The cycle report as HTML, rendered from what the cycle job recorded. */
export default async function Cycle({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!/^\d{1,9}$/.test(id)) notFound();
  const run = await cycleRun(Number(id));
  if (!run) notFound();
  const issues = (Array.isArray(run.summary.issues) ? run.summary.issues : []) as IssueLine[];
  const promotions = (Array.isArray(run.summary.promotions) ? run.summary.promotions : []) as unknown[];
  const failed = (Array.isArray(run.summary.failed_checks) ? run.summary.failed_checks : []).map(String);
  const champions = await championLog();
  return (
    <>
      <h1>Cycle report</h1>
      <p className="sub">Finished {run.finished_at} IST · {run.ok ? "completed" : "failed"}</p>
      <section className="card">
        <h2>Issues</h2>
        <div className="scroll">
          <table>
            <thead><tr><th>Market</th><th className="l">Horizon</th><th className="l">Status</th><th className="l">Model</th><th>Blocks</th><th className="l">Inputs</th><th className="l">Note</th></tr></thead>
            <tbody>
              {issues.map((i, k) => (
                <tr key={k}><td>{i.market}</td><td className="l">{HORIZON_LABEL[i.horizon as Horizon] ?? i.horizon}</td><td className="l">{i.status}</td><td className="l">{i.family ?? ""}</td><td>{i.blocks ?? ""}</td><td className="l">{i.degraded === undefined ? "" : i.degraded ? "degraded" : "complete"}</td><td className="l" style={{ whiteSpace: "normal" }}>{(i.reasons ?? []).join("; ") || i.why || ""}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      {promotions.length > 0 && (
        <section className="card"><h2>Promotion decisions</h2><ul>{promotions.map((p, k) => <li key={k}>{typeof p === "string" ? p : JSON.stringify(p)}</li>)}</ul></section>
      )}
      <section className="card">
        <h2>Checks</h2>
        {failed.length === 0 ? <p className="sub">All freshness, issue and drift checks passed.</p> : <ul>{failed.map((c) => <li key={c}>{c.replaceAll("_", " ")}: needs attention</li>)}</ul>}
      </section>
      <section className="card">
        <h2>Champions at the time of viewing</h2>
        <div className="scroll"><table><thead><tr><th>Market</th><th className="l">Horizon</th><th className="l">Model</th><th>Relative MAE</th><th>Since (IST)</th></tr></thead>
          <tbody>{champions.filter((c, k, all) => all.findIndex((o) => o.market === c.market && o.horizon === c.horizon) === k).map((c, k) => <tr key={k}><td>{c.market}</td><td className="l">{HORIZON_LABEL[c.horizon as Horizon] ?? c.horizon}</td><td className="l">{c.family}</td><td>{c.value.toFixed(3)}</td><td>{c.promoted_at}</td></tr>)}</tbody></table></div>
      </section>
    </>
  );
}
