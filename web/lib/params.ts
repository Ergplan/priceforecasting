import { issues, type Issue } from "./queries";
import { isHorizon, isMarket, type Horizon, type Market } from "./shape";

export interface Selection {
  market: Market;
  horizon: Horizon;
  issue: Issue | null;
  available: Issue[];
  area: string;
}

export class BadRequest extends Error {}

/** Validate market and horizon against the fixed lists and resolve the issue (latest by default). */
export async function select(
  marketParam: string | null | undefined,
  horizonParam: string | null | undefined,
  issueParam: string | null | undefined,
  fallbackHorizon: Horizon = "day_ahead",
  areaParam: string | null | undefined = "MKT",
): Promise<Selection> {
  const area = areaParam ?? "MKT";
  if (!/^[A-Z0-9]{1,8}$/.test(area)) throw new BadRequest("unknown area");
  const market = marketParam ?? "DAM";
  const horizon = horizonParam ?? fallbackHorizon;
  if (!isMarket(market)) throw new BadRequest("market must be DAM or GDAM");
  if (!isHorizon(horizon)) throw new BadRequest("unknown horizon");
  const available = await issues(market, horizon, area);
  const issue = issueParam ? (available.find((i) => i.issue_time === issueParam) ?? null) : (available[0] ?? null);
  if (issueParam && !issue) throw new BadRequest("no such issue");
  return { market, horizon, issue, available, area };
}
