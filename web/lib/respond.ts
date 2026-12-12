import { NextResponse } from "next/server";
import { BadRequest } from "./params";

export const NO_STORE = { "Cache-Control": "private, no-store" };

/** Read-only JSON handler: 400 on a bad parameter, 500 without leaking internals. */
export async function json(produce: () => Promise<unknown>): Promise<NextResponse> {
  try {
    return NextResponse.json(await produce(), { headers: NO_STORE });
  } catch (error) {
    if (error instanceof BadRequest) {
      return NextResponse.json({ error: error.message }, { status: 400, headers: NO_STORE });
    }
    console.error(error instanceof Error ? error.message : "request failed");
    return NextResponse.json({ error: "internal error" }, { status: 500, headers: NO_STORE });
  }
}
