import { health } from "@/lib/queries";
import { json } from "@/lib/respond";

export const dynamic = "force-dynamic";

export async function GET() {
  return json(() => health());
}
