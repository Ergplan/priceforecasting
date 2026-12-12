import { areas, type Issue } from "./queries";
import { select } from "./params";
import type { Horizon, Market } from "./shape";

export type Search = Promise<Record<string, string | string[] | undefined>>;

export function one(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

export function issueOptions(list: Issue[]) {
  return list.map((i) => ({ value: i.issue_time, label: `${i.issue_label}${i.degraded ? " (degraded)" : ""}` }));
}

export async function areaOptions() {
  return (await areas()).map((a) => ({ value: a, label: a === "MKT" ? "National (unconstrained MCP)" : a }));
}

/** Page-level selection: a bad parameter falls back to the default view instead of an error page. */
export async function pick(market: string | undefined, horizon: Horizon, issue: string | undefined, area: string | undefined) {
  try {
    return await select(market, horizon, issue, horizon, area);
  } catch {
    return await select("DAM" satisfies Market, horizon, null, horizon, "MKT");
  }
}
