import { backtests, championByBand, championLog, liveTracking } from "@/lib/queries";
import { HORIZON_LABEL, HORIZONS, MARKETS, rupees, shortDate, type Horizon } from "@/lib/shape";

export const dynamic = "force-dynamic";

const pct = (v: number | null) => (v === null ? "–" : `${(v * 100).toFixed(1)}%`);
const ratio = (v: number | null) => (v === null ? "–" : v.toFixed(3));

export default async function Accuracy() {
  const [runs, byBand, champions, live] = await Promise.all([backtests(), championByBand(), championLog(), liveTracking()]);
  return (
    <>
      <h1>Accuracy</h1>
      <p className="sub">Out-of-sample results from the rolling-origin backtest: each forecast used only data published before its issue time. The seasonal-naive baseline is scored on the same blocks. The champion was chosen on these same windows, so its figure is a selected best, not an independent test.</p>
      {MARKETS.flatMap((market) => HORIZONS.map((horizon) => {
        const list = runs.filter((r) => r.market === market && r.horizon === horizon);
        if (list.length === 0) return null;
        return (
          <section className="card" key={`${market}-${horizon}`}>
            <h2>{market} · {HORIZON_LABEL[horizon]}</h2>
            <p className="sub">Issues {list[0].first_issue} to {list[0].last_issue}. Relative MAE below 1 beats the baseline.</p>
            <div className="scroll">
              <table>
                <thead><tr><th>Model</th><th>MAE (Rs/MWh)</th><th>Baseline MAE</th><th>Relative MAE</th><th>P10 to P90 coverage</th><th>Issues</th><th>Blocks</th><th className="l">Status</th></tr></thead>
                <tbody>
                  {list.map((r) => (
                    <tr key={r.run_id}>
                      <td>{r.model.replaceAll("_", " ")}</td><td>{rupees(r.mae)}</td><td>{rupees(r.naive_mae)}</td><td>{ratio(r.rmae)}</td><td>{pct(r.coverage)}</td><td>{r.issues}</td><td>{rupees(r.n)}</td>
                      <td className="l">{r.champion ? <span className="flag ok">● Champion</span> : r.model === "seasonal_naive" ? "Baseline" : ""}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        );
      }))}
      {runs.length === 0 && <section className="card"><div className="empty">No backtest has been recorded.</div></section>}
      {byBand.length > 0 && (
        <section className="card">
          <h2>Champion accuracy by time of day</h2>
          <p className="sub">Night 22:00 to 06:00, morning 06:00 to 09:00, solar 09:00 to 17:00, evening peak 17:00 to 22:00.</p>
          <div className="scroll">
            <table>
              <thead><tr><th>Market</th><th className="l">Horizon</th><th className="l">Model</th><th className="l">Time of day</th><th>MAE (Rs/MWh)</th><th>Relative MAE</th><th>Coverage</th></tr></thead>
              <tbody>
                {byBand.map((r, i) => (
                  <tr key={i}><td>{r.market}</td><td className="l">{HORIZON_LABEL[r.horizon as Horizon] ?? r.horizon}</td><td className="l">{r.model}</td><td className="l">{r.block_group.replaceAll("_", " ")}</td><td>{rupees(r.mae)}</td><td>{ratio(r.rmae)}</td><td>{pct(r.coverage)}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
      <section className="card">
        <h2>Issued day-ahead forecasts against outcomes</h2>
        <p className="sub">Realised error of the forecasts actually issued, per delivery day, beside the seasonal naive (same block a week earlier). Only forecasts written before their outcome was published are counted.</p>
        {live.length === 0 ? <div className="empty">No issued forecast has an outcome yet.</div> : (
          <div className="scroll tall">
            <table>
              <thead><tr><th>Delivery day</th><th className="l">Market</th><th>MAE (Rs/MWh)</th><th>Baseline MAE</th><th>Inside P10 to P90</th><th>Blocks</th></tr></thead>
              <tbody>
                {live.map((r, i) => <tr key={i}><td>{shortDate(r.delivery_date)}</td><td className="l">{r.market}</td><td>{rupees(r.mae)}</td><td>{rupees(r.naive_mae)}</td><td>{pct(r.coverage)}</td><td>{r.blocks}</td></tr>)}
              </tbody>
            </table>
          </div>
        )}
      </section>
      <section className="card">
        <h2>Champion log</h2>
        <p className="sub">Every promotion and reversal, newest first. The log is append-only.</p>
        {champions.length === 0 ? <div className="empty">No model has been promoted; the baseline is issued.</div> : (
          <div className="scroll tall">
            <table>
              <thead><tr><th>When (IST)</th><th className="l">Market</th><th className="l">Horizon</th><th className="l">Model</th><th>Relative MAE</th><th className="l">Reason</th></tr></thead>
              <tbody>
                {champions.map((c, i) => <tr key={i}><td>{c.promoted_at}</td><td className="l">{c.market}</td><td className="l">{HORIZON_LABEL[c.horizon as Horizon] ?? c.horizon}</td><td className="l">{c.family}</td><td>{c.value.toFixed(3)}</td><td className="l" style={{ whiteSpace: "normal" }}>{c.reason}</td></tr>)}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}
