"""The only code path that writes price_actual and clearing_curve."""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import psycopg
import yaml
from psycopg import sql


@dataclass(frozen=True)
class PriceRow:
    market: str
    area: str
    delivery_date: date
    block: int
    price_rs_mwh: Decimal
    cleared_mw: Decimal | None
    unconstrained_mw: Decimal | None
    purchase_bid_mw: Decimal | None
    sell_bid_mw: Decimal | None
    congestion: bool | None
    components: dict[str, float] | None
    available_at: datetime
    available_at_basis: str


@dataclass(frozen=True)
class CurveRow:
    market: str
    delivery_date: date
    block: int
    side: str
    price_low_rs_mwh: Decimal
    price_rs_mwh: Decimal
    cumulative_mw: Decimal
    available_at: datetime
    available_at_basis: str


@contextmanager
def _writer(conn: psycopg.Connection) -> Iterator[None]:
    with conn.transaction():
        conn.execute("SET LOCAL iexf.writer = 'store.load'")
        yield


def _audit(conn: psycopg.Connection, table: str, action: str, n: int, raw_id: int | None) -> None:
    conn.execute(
        "INSERT INTO audit_log (table_name, action, row_count, raw_file_id) VALUES (%s,%s,%s,%s)",
        (table, action, n, raw_id),
    )


def load_prices(conn: psycopg.Connection, rows: Iterable[PriceRow], raw_file_id: int) -> int:
    """Upsert price rows. Reloading identical data changes nothing.

    If a stored value differs from the new one, the source revised it: the row takes
    the new value and available_at becomes the time the revising file was fetched,
    so a revision is never treated as known earlier than we saw it. The old value is
    kept in audit_log. Returns the number of rows inserted or changed.
    """
    rows = list(rows)
    changed = 0
    with _writer(conn):
        fetched = conn.execute(
            "SELECT fetched_at FROM raw_file WHERE id = %s", (raw_file_id,)
        ).fetchone()
        if fetched is None:
            raise ValueError(f"raw_file {raw_file_id} does not exist")
        for r in rows:
            old = conn.execute(
                "SELECT price_rs_mwh FROM price_actual WHERE market=%s AND area=%s "
                "AND delivery_date=%s AND block=%s",
                (r.market, r.area, r.delivery_date, r.block),
            ).fetchone()
            if old is not None and old[0] != r.price_rs_mwh:
                conn.execute(
                    "INSERT INTO audit_log (table_name, action, row_count, raw_file_id, detail) "
                    "VALUES ('price_actual', 'revision', 1, %s, %s)",
                    (
                        raw_file_id,
                        json.dumps(
                            {
                                "market": r.market,
                                "area": r.area,
                                "delivery_date": r.delivery_date.isoformat(),
                                "block": r.block,
                                "old_price": str(old[0]),
                                "new_price": str(r.price_rs_mwh),
                            }
                        ),
                    ),
                )
            cur = conn.execute(
                """
                INSERT INTO price_actual AS p (market, area, delivery_date, block, price_rs_mwh,
                    cleared_mw, unconstrained_mw, purchase_bid_mw, sell_bid_mw, congestion,
                    components, available_at, available_at_basis, raw_file_id)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (market, area, delivery_date, block) DO UPDATE SET
                    price_rs_mwh = EXCLUDED.price_rs_mwh,
                    cleared_mw = EXCLUDED.cleared_mw,
                    unconstrained_mw = EXCLUDED.unconstrained_mw,
                    purchase_bid_mw = EXCLUDED.purchase_bid_mw,
                    sell_bid_mw = EXCLUDED.sell_bid_mw,
                    congestion = EXCLUDED.congestion,
                    components = EXCLUDED.components,
                    available_at = %s,
                    available_at_basis = 'observed',
                    raw_file_id = EXCLUDED.raw_file_id
                WHERE (p.price_rs_mwh, p.cleared_mw, p.unconstrained_mw, p.purchase_bid_mw,
                       p.sell_bid_mw, p.congestion)
                    IS DISTINCT FROM
                      (EXCLUDED.price_rs_mwh, EXCLUDED.cleared_mw, EXCLUDED.unconstrained_mw,
                       EXCLUDED.purchase_bid_mw, EXCLUDED.sell_bid_mw, EXCLUDED.congestion)
                """,
                (
                    r.market,
                    r.area,
                    r.delivery_date,
                    r.block,
                    r.price_rs_mwh,
                    r.cleared_mw,
                    r.unconstrained_mw,
                    r.purchase_bid_mw,
                    r.sell_bid_mw,
                    r.congestion,
                    json.dumps(r.components) if r.components is not None else None,
                    r.available_at,
                    r.available_at_basis,
                    raw_file_id,
                    fetched[0],
                ),
            )
            changed += cur.rowcount
        if changed:
            _audit(conn, "price_actual", "upsert", changed, raw_file_id)
    return changed


def load_curves(conn: psycopg.Connection, rows: Iterable[CurveRow], raw_file_id: int) -> int:
    rows = list(rows)
    changed = 0
    with _writer(conn):
        for r in rows:
            cur = conn.execute(
                """
                INSERT INTO clearing_curve AS c (market, delivery_date, block, side,
                    price_low_rs_mwh, price_rs_mwh, cumulative_mw, method, available_at,
                    available_at_basis, raw_file_id)
                VALUES (%s,%s,%s,%s,%s,%s,%s,'data',%s,%s,%s)
                ON CONFLICT (market, delivery_date, block, side, price_rs_mwh) DO UPDATE SET
                    cumulative_mw = EXCLUDED.cumulative_mw,
                    available_at = EXCLUDED.available_at,
                    available_at_basis = EXCLUDED.available_at_basis,
                    raw_file_id = EXCLUDED.raw_file_id
                WHERE c.cumulative_mw IS DISTINCT FROM EXCLUDED.cumulative_mw
                """,
                (
                    r.market,
                    r.delivery_date,
                    r.block,
                    r.side,
                    r.price_low_rs_mwh,
                    r.price_rs_mwh,
                    r.cumulative_mw,
                    r.available_at,
                    r.available_at_basis,
                    raw_file_id,
                ),
            )
            changed += cur.rowcount
        if changed:
            _audit(conn, "clearing_curve", "upsert", changed, raw_file_id)
    return changed


@dataclass(frozen=True)
class WeatherRow:
    point: str
    variable: str
    valid_time: datetime
    lead_days: int
    value: float
    available_at: datetime


def load_weather(conn: psycopg.Connection, rows: Iterable[WeatherRow], raw_file_id: int) -> int:
    """Bulk upsert of weather values. Returns rows inserted or changed.

    A changed value is a revision at the source: it becomes available no earlier
    than the time the revising file was fetched.
    """
    rows = list(rows)
    if not rows:
        return 0
    with _writer(conn):
        fetched = conn.execute(
            "SELECT fetched_at FROM raw_file WHERE id = %s", (raw_file_id,)
        ).fetchone()
        if fetched is None:
            raise ValueError(f"raw_file {raw_file_id} does not exist")
        # may run several times inside one outer transaction (rebuild), so reuse the table
        conn.execute(
            "CREATE TEMP TABLE IF NOT EXISTS _w (point text, variable text, "
            "valid_time timestamptz, lead_days smallint, value real, "
            "available_at timestamptz) ON COMMIT DROP"
        )
        conn.execute("TRUNCATE _w")
        with conn.cursor().copy("COPY _w FROM STDIN") as copy:
            for r in rows:
                copy.write_row(
                    (r.point, r.variable, r.valid_time, r.lead_days, r.value, r.available_at)
                )
        n = conn.execute(
            """
            INSERT INTO weather AS w
            SELECT point, variable, valid_time, lead_days, value, available_at, %s FROM _w
            ON CONFLICT (point, variable, lead_days, valid_time) DO UPDATE SET
                value = EXCLUDED.value,
                available_at = GREATEST(EXCLUDED.available_at, %s),
                raw_file_id = EXCLUDED.raw_file_id
            WHERE w.value IS DISTINCT FROM EXCLUDED.value
            """,
            (raw_file_id, fetched[0]),
        ).rowcount
        if n:
            _audit(conn, "weather", "upsert", n, raw_file_id)
    return n


def load_state_month(
    conn: psycopg.Connection, rows: Iterable[Any], available_at: datetime, raw_file_id: int
) -> int:
    """Upsert state-month rows (iexf.ingest.grid_monthly.StateMonth)."""
    changed = 0
    with _writer(conn):
        for r in rows:
            changed += conn.execute(
                """
                INSERT INTO state_month AS s (state, region, month, energy_req_mu, energy_met_mu,
                    peak_demand_mw, peak_met_mw, available_at, raw_file_id)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (state, month) DO UPDATE SET
                    energy_req_mu = EXCLUDED.energy_req_mu, energy_met_mu = EXCLUDED.energy_met_mu,
                    peak_demand_mw = EXCLUDED.peak_demand_mw, peak_met_mw = EXCLUDED.peak_met_mw,
                    raw_file_id = EXCLUDED.raw_file_id
                WHERE (s.energy_req_mu, s.energy_met_mu, s.peak_demand_mw, s.peak_met_mw)
                    IS DISTINCT FROM (EXCLUDED.energy_req_mu, EXCLUDED.energy_met_mu,
                                      EXCLUDED.peak_demand_mw, EXCLUDED.peak_met_mw)
                """,
                (
                    r.state,
                    r.region,
                    r.month,
                    r.energy_req_mu,
                    r.energy_met_mu,
                    r.peak_demand_mw,
                    r.peak_met_mw,
                    available_at,
                    raw_file_id,
                ),
            ).rowcount
        if changed:
            _audit(conn, "state_month", "upsert", changed, raw_file_id)
    return changed


REBUILDABLE = ("price_actual", "clearing_curve", "weather")


def clear_parsed(conn: psycopg.Connection, tables: tuple[str, ...] = REBUILDABLE) -> None:
    """Empty parsed tables so they can be rebuilt from raw files."""
    if set(tables) - set(REBUILDABLE):
        raise ValueError(f"not rebuildable: {set(tables) - set(REBUILDABLE)}")
    with _writer(conn):
        for table in tables:
            n = conn.execute(sql.SQL("DELETE FROM {}").format(sql.Identifier(table))).rowcount
            _audit(conn, table, "clear_for_rebuild", n, None)


def seed_market_rule(conn: psycopg.Connection, path: Path) -> int:
    """Replace market_rule with the contents of config/market_rule.yaml."""
    spec = yaml.safe_load(path.read_text())
    n = 0
    with conn.transaction():
        conn.execute("DELETE FROM market_rule")
        for rule in spec["rules"]:
            for market in rule["market"]:
                conn.execute(
                    "INSERT INTO market_rule (market, valid_from, valid_to, floor, cap, source, "
                    "verified) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    (
                        market,
                        rule["valid_from"],
                        rule.get("valid_to"),
                        rule.get("floor", spec["floor"]["value"]),
                        rule["cap"],
                        rule["evidence"],
                        rule["verified"],
                    ),
                )
                n += 1
    return n
