import { championLog, modelVersions } from "@/lib/queries";
import { json } from "@/lib/respond";

export const dynamic = "force-dynamic";

// GET /api/registry : the champion log (newest first) and recent model versions.
export async function GET() {
  return json(async () => {
    const [champions, versions] = await Promise.all([championLog(), modelVersions()]);
    return { champions, versions };
  });
}
