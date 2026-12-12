import Link from "next/link";
import { cycleRuns, health } from "@/lib/queries";
import { HORIZON_LABEL, type Horizon } from "@/lib/shape";

export const dynamic = "force-dynamic";

export default async function HealthPage() {
  const [h, cycles] = await Promise.all([health(), cycleRuns()]);
  return (
    <>
      <h1>Data and jobs</h1>
      <p className="sub">How fresh the inputs are, when each forecast was last issued, and what the jobs reported.</p>
      <section className="card">
        <h2>Data freshness</h2>
        <div className="scroll">
          <table>
            <thead><tr><th>Source</th><th>Latest</th><th className="l">Status</th></tr></thead>
            <tbody>
              {h.prices.map((p) => (
                <tr key={p.market}><td>IEX {p.market} prices</td><td>{p.last_date}</td>
                  <td className="l">{p.age_days <= 0 ? <span className="flag ok">● Current</span> : <span className="flag bad">▲ {p.age_days} day{p.age_days === 1 ? "" : "s"} behind</span>}</td></tr>
              ))}
              <tr><td>Weather (reanalysis)</td><td>{h.weather.last_valid ?? "–"}</td><td className="l" /></tr>
            </tbody>
          </table>
        </div>
        <p className="note">IEX publishes prices for a delivery day on the previous afternoon, so current means today's delivery prices are loaded.</p>
      </section>
      <section className="card">
        <h2>Latest issue per market and horizon</h2>
        {h.issues.length === 0 ? <div className="empty">No forecast has been issued.</div> : (
          <div className="scroll">
            <table>
              <thead><tr><th>Market</th><th className="l">Horizon</th><th>Issued (IST)</th><th>Hours ago</th><th className="l">Inputs</th></tr></thead>
              <tbody>
                {h.issues.map((i) => (
                  <tr key={`${i.market}-${i.horizon}`}><td>{i.market}</td><td className="l">{HORIZON_LABEL[i.horizon as Horizon] ?? i.horizon}</td><td>{i.last_issue}</td><td>{i.age_hours}</td>
                    <td className="l">{i.degraded ? <span className="flag bad">▲ Degraded</span> : <span className="flag ok">● Complete</span>}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      <section className="card">
        <h2>Cycle reports</h2>
        {cycles.length === 0 ? <div className="empty">No 15-day cycle has run.</div> : (
          <ul>{cycles.map((c) => <li key={c.id}><Link href={`/cycle/${c.id}`}>Cycle of {c.finished_at} IST</Link> {c.ok ? "" : "(failed)"}</li>)}</ul>
        )}
      </section>
      <section className="card">
        <h2>Job runs</h2>
        {h.jobs.length === 0 ? <div className="empty">No job run is recorded.</div> : (
          <div className="scroll tall">
            <table>
              <thead><tr><th>Job</th><th>Started</th><th>Finished</th><th className="l">Result</th><th className="l">Summary</th></tr></thead>
              <tbody>
                {h.jobs.map((j, i) => (
                  <tr key={i}><td>{j.job}</td><td>{j.started_at}</td><td>{j.finished_at}</td>
                    <td className="l">{j.ok ? <span className="flag ok">● OK</span> : <span className="flag bad">▲ Failed</span>}</td>
                    <td className="l" style={{ whiteSpace: "normal", fontSize: 12 }}>{j.summary}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      <section className="card">
        <h2>Alerts</h2>
        {h.alerts.length === 0 ? <div className="empty">No alert has been raised.</div> : (
          <div className="scroll tall">
            <table>
              <thead><tr><th>Raised</th><th className="l">Kind</th><th className="l">Subject</th><th className="l">Emailed</th></tr></thead>
              <tbody>
                {h.alerts.map((a, i) => <tr key={i}><td>{a.raised_at}</td><td className="l">{a.kind.replaceAll("_", " ")}</td><td className="l" style={{ whiteSpace: "normal" }}>{a.subject}</td><td className="l">{a.emailed ? "yes" : "no"}</td></tr>)}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}
