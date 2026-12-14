// Pure helpers shared by pages, API routes and exports. No forecast is computed here.

export const MARKETS = ["DAM", "GDAM"] as const;
export const HORIZONS = ["day_ahead", "week_ahead", "month_ahead", "year_ahead"] as const;
export type Market = (typeof MARKETS)[number];
export type Horizon = (typeof HORIZONS)[number];

export const HORIZON_LABEL: Record<Horizon, string> = {
  day_ahead: "Day ahead",
  week_ahead: "Week ahead",
  month_ahead: "Month ahead",
  year_ahead: "Year ahead",
};

export function isMarket(value: string | undefined | null): value is Market {
  return MARKETS.includes(value as Market);
}

export function isHorizon(value: string | undefined | null): value is Horizon {
  return HORIZONS.includes(value as Horizon);
}

/** Block 1 is 00:00 to 00:15 IST. */
export function blockStart(block: number): string {
  if (!Number.isInteger(block) || block < 1 || block > 96) throw new RangeError(`block ${block}`);
  const minutes = (block - 1) * 15;
  const hh = String(Math.floor(minutes / 60)).padStart(2, "0");
  const mm = String(minutes % 60).padStart(2, "0");
  return `${hh}:${mm}`;
}

export function rupees(value: number | null | undefined, digits = 0): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "–";
  return value.toLocaleString("en-IN", { maximumFractionDigits: digits, minimumFractionDigits: digits });
}

/** Rs/MWh to Rs/kWh, for labels only. */
export function perKwh(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "–";
  return (value / 1000).toFixed(2);
}

export function mean(values: (number | null | undefined)[]): number | null {
  const present = values.filter((v): v is number => v !== null && v !== undefined && !Number.isNaN(v));
  if (present.length === 0) return null;
  return present.reduce((a, b) => a + b, 0) / present.length;
}

export interface BandRow {
  delivery_date: string;
  block: number;
  p10: number;
  p50: number;
  p90: number;
  actual: number | null;
  live?: boolean; // false when the forecast was written after its outcome was published
}

export interface Tracking {
  n: number;
  mae: number | null;
  coverage: number | null;
}

/** Realised error of an issue against the actuals that have arrived since. */
export function tracking(data: BandRow[]): Tracking {
  const scored = data.filter((r) => r.actual !== null);
  if (scored.length === 0) return { n: 0, mae: null, coverage: null };
  const mae = scored.reduce((a, r) => a + Math.abs(r.p50 - (r.actual as number)), 0) / scored.length;
  const inside = scored.filter((r) => (r.actual as number) >= r.p10 && (r.actual as number) <= r.p90).length;
  return { n: scored.length, mae, coverage: inside / scored.length };
}

export function toCsv(header: string[], body: (string | number | boolean | null)[][]): string {
  const cell = (v: string | number | boolean | null) => {
    if (v === null) return "";
    const s = String(v);
    return /[",\n]/.test(s) ? `"${s.replaceAll('"', '""')}"` : s;
  };
  return [header, ...body].map((line) => line.map(cell).join(",")).join("\n") + "\n";
}

/** Nice axis ticks covering [lo, hi]. */
export function ticks(lo: number, hi: number, target = 5): number[] {
  if (!(hi > lo)) return [lo];
  const raw = (hi - lo) / target;
  const pow = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * pow).find((s) => s >= raw) ?? raw;
  const out: number[] = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(Math.round(v * 1e6) / 1e6);
  return out;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/** "2026-12-13" to "13 Dec"; "2026-12" to "Dec 2026". Pure string work, no time zone involved. */
export function shortDate(iso: string): string {
  const [y, m, d] = iso.split("-");
  const month = MONTHS[Number(m) - 1] ?? m;
  return d ? `${Number(d)} ${month}` : `${month} ${y}`;
}

export interface DayRow {
  delivery_date: string;
  p10: number | null;
  p50: number | null;
  p90: number | null;
  actual: number | null;
  blocks: number;
}

/** Daily means of the block quantiles; the actual mean only when all forecast blocks have one. */
export function byDay(data: BandRow[]): DayRow[] {
  const days = new Map<string, BandRow[]>();
  for (const r of data) days.set(r.delivery_date, [...(days.get(r.delivery_date) ?? []), r]);
  return [...days.entries()].map(([delivery_date, list]) => ({
    delivery_date,
    p10: mean(list.map((r) => r.p10)),
    p50: mean(list.map((r) => r.p50)),
    p90: mean(list.map((r) => r.p90)),
    actual: list.every((r) => r.actual !== null) ? mean(list.map((r) => r.actual)) : null,
    blocks: list.length,
  }));
}

/** Sequential blue ramp, light to dark (dataviz palette steps 100 to 700). */
export const RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"];

export function rampStep(value: number, lo: number, hi: number): number {
  if (!(hi > lo)) return 0;
  return Math.min(RAMP.length - 1, Math.max(0, Math.floor(((value - lo) / (hi - lo)) * RAMP.length)));
}

/** The delivery day to show at block level: the one asked for if the issue covers it, else the first. */
export function pickDay(days: string[], wanted: string | undefined): string | null {
  if (days.length === 0) return null;
  return wanted !== undefined && days.includes(wanted) ? wanted : days[0];
}
