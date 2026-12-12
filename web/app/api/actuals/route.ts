import type { NextRequest } from "next/server";
import { BadRequest } from "@/lib/params";
import { actuals } from "@/lib/queries";
import { json } from "@/lib/respond";

export const dynamic = "force-dynamic";

const DATE = /^\d{4}-\d{2}-\d{2}$/;
const MAX_DAYS = 366;

// GET /api/actuals?market=DAM|GDAM|RTM&area=MKT&from=YYYY-MM-DD&to=YYYY-MM-DD
export async function GET(request: NextRequest) {
  const q = request.nextUrl.searchParams;
  return json(async () => {
    const market = q.get("market") ?? "DAM";
    const area = q.get("area") ?? "MKT";
    const from = q.get("from") ?? "";
    const to = q.get("to") ?? from;
    if (!["DAM", "GDAM", "RTM"].includes(market)) throw new BadRequest("market must be DAM, GDAM or RTM");
    if (!/^[A-Z0-9]{1,8}$/.test(area)) throw new BadRequest("unknown area");
    if (!DATE.test(from) || !DATE.test(to)) throw new BadRequest("from and to must be YYYY-MM-DD");
    const days = (Date.parse(to) - Date.parse(from)) / 86_400_000;
    if (Number.isNaN(days) || days < 0 || days > MAX_DAYS) throw new BadRequest(`range must be 0 to ${MAX_DAYS} days`);
    return { market, area, unit: "Rs/MWh", rows: await actuals(market, area, from, to) };
  });
}
