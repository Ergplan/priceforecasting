import type { NextRequest } from "next/server";
import { select } from "@/lib/params";
import { json } from "@/lib/respond";

export const dynamic = "force-dynamic";

// GET /api/issues?market=DAM&area=MKT&horizon=day_ahead
export async function GET(request: NextRequest) {
  const q = request.nextUrl.searchParams;
  return json(async () => {
    const s = await select(q.get("market"), q.get("horizon"), null, "day_ahead", q.get("area"));
    return { market: s.market, horizon: s.horizon, issues: s.available };
  });
}
