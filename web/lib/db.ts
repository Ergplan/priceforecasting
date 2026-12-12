import { Pool } from "pg";

// The web app only reads. In production DATABASE_URL_READONLY is the read-only role
// created by ops/readonly-role.sql; the engine's DATABASE_URL is never given to Vercel.
let pool: Pool | undefined;

export function db(): Pool {
  if (!pool) {
    const url = process.env.DATABASE_URL_READONLY;
    if (!url) throw new Error("DATABASE_URL_READONLY is not set");
    pool = new Pool({ connectionString: url, max: 3 });
  }
  return pool;
}

export async function rows<T>(sql: string, params: unknown[] = []): Promise<T[]> {
  const result = await db().query(sql, params);
  return result.rows as T[];
}
