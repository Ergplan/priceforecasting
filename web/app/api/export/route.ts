import ExcelJS from "exceljs";
import { NextResponse, type NextRequest } from "next/server";
import { BadRequest, select } from "@/lib/params";
import { exportRows } from "@/lib/queries";
import { NO_STORE } from "@/lib/respond";
import { blockStart, toCsv } from "@/lib/shape";

export const dynamic = "force-dynamic";

const HEADER = [
  "issue_time_ist", "market", "horizon", "scenario", "delivery_date", "block", "block_start_ist",
  "p10_rs_mwh", "p50_rs_mwh", "p90_rs_mwh", "model_version", "data_snapshot_id", "degraded",
];

// GET /api/export?market=DAM&area=MKT&horizon=day_ahead&format=csv|xlsx[&issue=...]
export async function GET(request: NextRequest) {
  const q = request.nextUrl.searchParams;
  try {
    const format = q.get("format") ?? "csv";
    if (format !== "csv" && format !== "xlsx") throw new BadRequest("format must be csv or xlsx");
    const s = await select(q.get("market"), q.get("horizon"), q.get("issue"), "day_ahead", q.get("area"));
    if (!s.issue) throw new BadRequest("no forecast has been issued for this market and horizon");
    const issue = s.issue;
    const data = await exportRows(s.market, s.horizon, issue.issue_time, s.area);
    const body = data.map((r) => [
      issue.issue_time, s.market, s.horizon, r.scenario, r.delivery_date, r.block, blockStart(r.block),
      r.p10, r.p50, r.p90, r.model_version, r.data_snapshot_id, r.degraded,
    ]);
    const name = `iex-${s.market}-${s.horizon}-${issue.issue_time.slice(0, 16).replace(/[:T]/g, "")}`;
    if (format === "csv") {
      return new NextResponse(toCsv(HEADER, body), {
        headers: {
          ...NO_STORE,
          "Content-Type": "text/csv; charset=utf-8",
          "Content-Disposition": `attachment; filename="${name}.csv"`,
        },
      });
    }
    const book = new ExcelJS.Workbook();
    const sheet = book.addWorksheet("forecast");
    sheet.addRow(HEADER);
    sheet.getRow(1).font = { bold: true };
    sheet.views = [{ state: "frozen", ySplit: 1 }];
    for (const line of body) sheet.addRow(line);
    const note = book.addWorksheet("about");
    note.addRows([
      ["Market", s.market], ["Horizon", s.horizon], ["Issued (IST)", issue.issue_time],
      ["Model version", issue.model_version], ["Degraded inputs", issue.degraded ? "yes" : "no"],
      ["Unit", "Rs/MWh; block 1 = 00:00 to 00:15 IST"],
      ["Quantiles", "P10, P50, P90 per block. Scenario rows other than base are sensitivity cases."],
    ]);
    const buffer = await book.xlsx.writeBuffer();
    return new NextResponse(buffer as ArrayBuffer, {
      headers: {
        ...NO_STORE,
        "Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "Content-Disposition": `attachment; filename="${name}.xlsx"`,
      },
    });
  } catch (error) {
    if (error instanceof BadRequest) {
      return NextResponse.json({ error: error.message }, { status: 400, headers: NO_STORE });
    }
    console.error(error instanceof Error ? error.message : "export failed");
    return NextResponse.json({ error: "internal error" }, { status: 500, headers: NO_STORE });
  }
}
