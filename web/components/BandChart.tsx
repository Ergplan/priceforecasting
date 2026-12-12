"use client";

import { useMemo, useRef, useState } from "react";
import { rupees, ticks } from "@/lib/shape";

export interface ChartPoint {
  label: string; // tooltip header, e.g. "13 Dec, 09:00 to 09:15"
  p10: number;
  p50: number;
  p90: number;
  ref: number | null;
}

interface Props {
  points: ChartPoint[];
  refLabel: string | null; // name of the comparison line; null when there is none
  xTicks: { index: number; label: string }[];
  markers?: boolean; // dots on each point, for short monthly series
  ariaLabel: string;
}

const W = 960;
const H = 320;
const M = { top: 26, right: 30, bottom: 30, left: 58 };

export default function BandChart({ points, refLabel, xTicks, markers = false, ariaLabel }: Props) {
  const [hover, setHover] = useState<number | null>(null);
  const box = useRef<HTMLDivElement>(null);
  const n = points.length;

  const geom = useMemo(() => {
    const values = points.flatMap((p) => [p.p10, p.p90, p.p50, ...(p.ref === null ? [] : [p.ref])]);
    const top = Math.max(...values, 1);
    const yt = ticks(0, top * 1.05);
    const yMax = Math.max(yt[yt.length - 1] ?? top, top);
    const x = (i: number) => M.left + (n <= 1 ? 0.5 : i / (n - 1)) * (W - M.left - M.right);
    const y = (v: number) => M.top + (1 - v / yMax) * (H - M.top - M.bottom);
    const line = (get: (p: ChartPoint) => number | null) => {
      let d = "";
      let pen = false;
      points.forEach((p, i) => {
        const v = get(p);
        if (v === null) { pen = false; return; }
        d += `${pen ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`;
        pen = true;
      });
      return d;
    };
    const upper = points.map((p, i) => `${x(i).toFixed(1)},${y(p.p90).toFixed(1)}`);
    const lower = points.map((p, i) => `${x(i).toFixed(1)},${y(p.p10).toFixed(1)}`).reverse();
    const band = n > 1 ? `M${upper.join("L")}L${lower.join("L")}Z` : "";
    return { yt, x, y, band, median: line((p) => p.p50), ref: line((p) => p.ref) };
  }, [points, n]);

  if (n === 0) return <div className="empty">No forecast has been issued yet.</div>;

  const onMove = (event: React.PointerEvent<SVGSVGElement>) => {
    const rect = event.currentTarget.getBoundingClientRect();
    const sx = ((event.clientX - rect.left) / rect.width) * W;
    const t = (sx - M.left) / (W - M.left - M.right);
    setHover(Math.min(n - 1, Math.max(0, Math.round(t * (n - 1)))));
  };

  const h = hover === null ? null : points[hover];
  const tipLeft = hover === null ? 0 : (geom.x(hover) / W) * 100;

  return (
    <div>
      <div className="legend" aria-hidden="true">
        <span><i style={{ borderColor: "var(--series-1)" }} />Forecast median (P50)</span>
        <span><i className="band" />P10 to P90 range</span>
        {refLabel && <span><i style={{ borderColor: "var(--series-2)" }} />{refLabel}</span>}
      </div>
      <div className="chart" ref={box}>
        <svg
          viewBox={`0 0 ${W} ${H}`} role="img" aria-label={ariaLabel}
          onPointerMove={onMove} onPointerLeave={() => setHover(null)}
        >
          {geom.yt.map((v) => (
            <g key={v}>
              <line x1={M.left} x2={W - M.right} y1={geom.y(v)} y2={geom.y(v)} stroke={v === 0 ? "var(--axis)" : "var(--grid)"} strokeWidth="1" />
              <text x={M.left - 8} y={geom.y(v) + 4} textAnchor="end" fontSize="11" fill="var(--text-secondary)">{rupees(v)}</text>
            </g>
          ))}
          {xTicks.map((t) => (
            <text key={t.index} x={geom.x(t.index)} y={H - 10} textAnchor="middle" fontSize="11" fill="var(--text-secondary)">{t.label}</text>
          ))}
          <text x={4} y={11} fontSize="11" fill="var(--text-secondary)">Rs/MWh</text>
          <path d={geom.band} fill="var(--series-1)" opacity="0.2" />
          {refLabel && <path d={geom.ref} fill="none" stroke="var(--series-2)" strokeWidth="2" strokeLinejoin="round" />}
          <path d={geom.median} fill="none" stroke="var(--series-1)" strokeWidth="2" strokeLinejoin="round" />
          {markers && points.map((p, i) => (
            <circle key={i} cx={geom.x(i)} cy={geom.y(p.p50)} r="4" fill="var(--series-1)" stroke="var(--surface-1)" strokeWidth="2" />
          ))}
          {h && hover !== null && (
            <g>
              <line x1={geom.x(hover)} x2={geom.x(hover)} y1={M.top} y2={H - M.bottom} stroke="var(--axis)" strokeWidth="1" />
              <circle cx={geom.x(hover)} cy={geom.y(h.p50)} r="4" fill="var(--series-1)" stroke="var(--surface-1)" strokeWidth="2" />
              {h.ref !== null && <circle cx={geom.x(hover)} cy={geom.y(h.ref)} r="4" fill="var(--series-2)" stroke="var(--surface-1)" strokeWidth="2" />}
            </g>
          )}
        </svg>
        {h && (
          <div className="tip" style={tipLeft > 60 ? { right: `${100 - tipLeft + 1.5}%`, top: 8 } : { left: `${tipLeft + 1.5}%`, top: 8 }}>
            <b>{h.label}</b>
            <div><span><i style={{ borderColor: "var(--series-1)" }} />P50</span><span>{rupees(h.p50)}</span></div>
            <div><span>P10 to P90</span><span>{rupees(h.p10)} to {rupees(h.p90)}</span></div>
            {refLabel && <div><span><i style={{ borderColor: "var(--series-2)" }} />{refLabel}</span><span>{rupees(h.ref)}</span></div>}
          </div>
        )}
      </div>
      <details>
        <summary>Show as table</summary>
        <div className="scroll tall">
          <table>
            <thead><tr><th>Period</th><th>P10</th><th>P50</th><th>P90</th>{refLabel && <th>{refLabel}</th>}</tr></thead>
            <tbody>
              {points.map((p, i) => (
                <tr key={i}><td>{p.label}</td><td>{rupees(p.p10)}</td><td>{rupees(p.p50)}</td><td>{rupees(p.p90)}</td>{refLabel && <td>{rupees(p.ref)}</td>}</tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </div>
  );
}
