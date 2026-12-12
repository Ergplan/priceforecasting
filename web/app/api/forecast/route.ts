import type { NextRequest } from "next/server";
import { select } from "@/lib/params";
import { bands } from "@/lib/queries";
import { json } from "@/lib/respond";

export const dynamic = "force-dynamic";

// GET /api/forecast?market=DAM&area=MKT&horizon=day_ahead[&issue=...][&scenario=base]
export async function GET(request: NextRequest) {
  const q = request.nextUrl.searchParams;
  return json(async () => {
    const s = await select(q.get("market"), q.get("horizon"), q.get("issue"), "day_ahead", q.get("area"));
    if (!s.issue) return { market: s.market, horizon: s.horizon, issue: null, rows: [] };
    const scenario = q.get("scenario") ?? "base";
    return {
      market: s.market,
      horizon: s.horizon,
      unit: "Rs/MWh",
      scenario,
      issue: s.issue,
      rows: await bands(s.market, s.horizon, s.issue.issue_time, scenario, s.area),
    };
  });
}
