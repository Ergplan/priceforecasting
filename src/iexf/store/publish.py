"""Publish what the web app reads from the job database to the web database.

The job runner keeps the full history (weather alone is over 2 GB); the site's database
holds only what its pages read. `publish` copies, table by table, the rows the target
does not have yet, in one transaction per table, and never updates or deletes a row
there except a revised realised price, which it overwrites as the ingestion path does
in the job database. Rows are copied verbatim; nothing is recomputed.

What is not copied: raw files other than those the copied rows cite, clearing curves,
model artifacts, audit and weather history (only the newest same-day weather rows,
for the freshness line), and for scenario forecasts other than the base case, the P10
and P90 (the pages show scenarios at P50 only; the job database keeps every quantile).
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import timedelta
from typing import LiteralString, cast

import psycopg

from iexf.store import db

PRICE_OVERLAP = timedelta(days=7)  # revised prices are re-sent for this many days back
WEATHER_DAYS = 3
# Rows of the forecast table that go to the web: every base row, P50 of other scenarios.
FORECAST_ROWS = "(scenario = 'base' OR quantile = 0.50)"
GUARDED = ("price_actual", "weather", "state_month")  # single-writer trigger tables


def _sql(text: str) -> LiteralString:
    """SQL built here from this module's own table and column names, never from input."""
    return cast(LiteralString, text)


def _columns(conn: psycopg.Connection, table: str) -> list[str]:
    rows = conn.execute(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema = current_schema() AND table_name = %s ORDER BY ordinal_position",
        (table,),
    ).fetchall()
    return [r[0] for r in rows]


def _key(conn: psycopg.Connection, table: str) -> list[str]:
    rows = conn.execute(
        "SELECT a.attname FROM pg_index i JOIN pg_attribute a "
        " ON a.attrelid = i.indrelid AND a.attnum = ANY(i.indkey) "
        "WHERE i.indrelid = %s::regclass AND i.indisprimary ORDER BY a.attnum",
        (table,),
    ).fetchall()
    return [r[0] for r in rows]


def _copy(
    src: psycopg.Connection,
    dst: psycopg.Connection,
    table: str,
    where: str = "TRUE",
    params: Iterable[object] = (),
    update: bool = False,
) -> int:
    """Copy `SELECT * FROM table WHERE where` from src into dst; returns rows added or changed.

    The rows go through a staging table so that rows already present are skipped
    (or, with `update`, overwritten where they differ) in one statement.
    """
    cols = _columns(src, table)
    if cols != _columns(dst, table):
        raise RuntimeError(f"{table} has different columns in the two databases; migrate first")
    names = ", ".join(cols)
    key = _key(dst, table)
    on_conflict = "DO NOTHING"
    if update:
        rest = [c for c in cols if c not in key]
        sets = ", ".join(f"{c} = EXCLUDED.{c}" for c in rest)
        differs = " OR ".join(f"{table}.{c} IS DISTINCT FROM EXCLUDED.{c}" for c in rest)
        on_conflict = f"({', '.join(key)}) DO UPDATE SET {sets} WHERE {differs}"
    query = f"COPY (SELECT {names} FROM {table} WHERE {where}) TO STDOUT (FORMAT BINARY)"
    with dst.transaction():
        if table in GUARDED:
            dst.execute("SET LOCAL iexf.writer = 'store.load'")
        dst.execute(_sql(f"CREATE TEMP TABLE _stage (LIKE {table}) ON COMMIT DROP"))
        with (
            src.cursor().copy(_sql(query), list(params)) as out,
            dst.cursor().copy(_sql(f"COPY _stage ({names}) FROM STDIN (FORMAT BINARY)")) as into,
        ):
            for chunk in out:
                into.write(chunk)
        cur = dst.execute(
            _sql(
                f"INSERT INTO {table} ({names}) SELECT {names} FROM _stage "
                f"ON CONFLICT {on_conflict}"
            )
        )
        return cur.rowcount


def _cited_raw_files(src, dst, table: str, where: str, params: list[object]) -> int:
    ids = [
        r[0]
        for r in src.execute(
            f"SELECT DISTINCT raw_file_id FROM {table} WHERE {where}",
            params,  # type: ignore[arg-type]
        ).fetchall()
    ]
    return _copy(src, dst, "raw_file", "id = ANY(%s)", [ids]) if ids else 0


def _scalar(conn: psycopg.Connection, sql: str) -> object:
    row = conn.execute(sql).fetchone()  # type: ignore[arg-type]
    return row[0] if row else None


def publish(src: psycopg.Connection, dst: psycopg.Connection) -> dict[str, int]:
    """Bring the web database up to date with the job database. Returns rows per table."""
    db.migrate(dst)
    out: dict[str, int] = {}

    # Realised prices: the last week again (revisions), everything newer.
    since = _scalar(dst, "SELECT max(delivery_date) FROM price_actual")
    where, params = "TRUE", []
    if since is not None:
        where, params = "delivery_date >= %s", [since - PRICE_OVERLAP]  # type: ignore[operator]
    out["raw_file"] = _cited_raw_files(src, dst, "price_actual", where, params)
    out["price_actual"] = _copy(src, dst, "price_actual", where, params, update=True)

    # Weather: the newest same-day rows only (the health page shows how fresh they are).
    newest = _scalar(src, "SELECT max(valid_time) FROM weather WHERE lead_days = 0")
    if newest is not None:
        where = "lead_days = 0 AND valid_time > %s"
        params = [newest - timedelta(days=WEATHER_DAYS)]  # type: ignore[operator]
        out["raw_file"] += _cited_raw_files(src, dst, "weather", where, params)
        out["weather"] = _copy(src, dst, "weather", where, params)

    out["raw_file"] += _cited_raw_files(src, dst, "state_month", "TRUE", [])
    out["state_month"] = _copy(src, dst, "state_month")

    # Registry and backtests, parents before children.
    have = [r[0] for r in dst.execute("SELECT id FROM model_version").fetchall()]
    out["model_version"] = _copy(src, dst, "model_version", "NOT (id = ANY(%s))", [have])
    runs = [r[0] for r in dst.execute("SELECT run_id FROM backtest_run").fetchall()]
    out["backtest_run"] = _copy(src, dst, "backtest_run", "NOT (run_id = ANY(%s))", [runs])
    out["backtest_metric"] = _copy(src, dst, "backtest_metric", "NOT (run_id = ANY(%s))", [runs])
    for table in ("champion", "job_run", "alert"):
        top = _scalar(dst, f"SELECT coalesce(max(id), 0) FROM {table}")
        out[table] = _copy(src, dst, table, "id > %s", [top])
        dst.execute(
            f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
            f"greatest((SELECT max(id) FROM {table}), 1))"
        )

    # Forecast issues the target does not have, one issue at a time.
    have_issues = set(
        dst.execute("SELECT DISTINCT issue_time, market, horizon FROM forecast").fetchall()
    )
    issues = src.execute(
        "SELECT DISTINCT issue_time, market, horizon FROM forecast ORDER BY 1, 2, 3"
    ).fetchall()
    out["forecast"] = 0
    for issue in issues:
        if issue in have_issues:
            continue
        out["forecast"] += _copy(
            src,
            dst,
            "forecast",
            f"issue_time = %s AND market = %s AND horizon = %s AND {FORECAST_ROWS}",
            list(issue),
        )
    effects = [
        list(r) for r in dst.execute("SELECT DISTINCT issue_time, market FROM scenario_effect")
    ]
    out["scenario_effect"] = 0
    for issue_time, market in src.execute(
        "SELECT DISTINCT issue_time, market FROM scenario_effect"
    ).fetchall():
        if [issue_time, market] not in effects:
            out["scenario_effect"] += _copy(
                src, dst, "scenario_effect", "issue_time = %s AND market = %s", [issue_time, market]
            )
    return out
