import { backtests, championByBand, championLog, liveTracking } from "@/lib/queries";
import { json } from "@/lib/respond";

export const dynamic = "force-dynamic";

// GET /api/accuracy : out-of-sample backtest numbers with the baseline beside them.
export async function GET() {
  return json(async () => {
    const [runs, byBand, champions, live] = await Promise.all([
      backtests(),
      championByBand(),
      championLog(),
      liveTracking(),
    ]);
    return { unit: "Rs/MWh", runs, byBand, champions, live };
  });
}
