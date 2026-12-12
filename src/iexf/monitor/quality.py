"""Data quality checks on price_actual and clearing_curve. Gaps are listed, never filled."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date

import psycopg

BUCKET = 1000  # Rs/MWh width of the price steps IEX publishes for the curves


@dataclass
class QualityReport:
    market: str
    first_date: date | None = None
    last_date: date | None = None
    days_expected: int = 0
    days_complete: int = 0
    missing_days: list[date] = field(default_factory=list)
    partial_days: dict[date, int] = field(default_factory=dict)
    out_of_bounds: list[tuple[date, int, float]] = field(default_factory=list)
    no_rule: int = 0
    congested_blocks: int = 0
    total_blocks: int = 0

    @property
    def ok(self) -> bool:
        return not (self.missing_days or self.partial_days or self.out_of_bounds or self.no_rule)


def check_prices(conn: psycopg.Connection, market: str, area: str = "ALL") -> QualityReport:
    rep = QualityReport(market)
    span = conn.execute(
        "SELECT min(delivery_date), max(delivery_date), count(*), "
        "count(*) FILTER (WHERE congestion) FROM price_actual WHERE market=%s AND area=%s",
        (market, area),
    ).fetchone()
    assert span is not None
    rep.first_date, rep.last_date, rep.total_blocks, rep.congested_blocks = span
    if rep.first_date is None or rep.last_date is None:
        return rep
    rep.days_expected = (rep.last_date - rep.first_date).days + 1
    per_day = conn.execute(
        "SELECT d::date, count(p.block) FROM generate_series(%s::date, %s::date, '1 day') d "
        "LEFT JOIN price_actual p ON p.delivery_date = d::date AND p.market=%s AND p.area=%s "
        "GROUP BY 1 ORDER BY 1",
        (rep.first_date, rep.last_date, market, area),
    ).fetchall()
    for day, n in per_day:
        if n == 96:
            rep.days_complete += 1
        elif n == 0:
            rep.missing_days.append(day)
        else:
            rep.partial_days[day] = n
    bounds = conn.execute(
        "SELECT p.delivery_date, p.block, p.price_rs_mwh, r.cap IS NULL "
        "FROM price_actual p LEFT JOIN market_rule r ON r.market = p.market "
        " AND p.delivery_date >= r.valid_from "
        " AND (r.valid_to IS NULL OR p.delivery_date <= r.valid_to) "
        "WHERE p.market=%s AND p.area=%s "
        " AND (r.cap IS NULL OR p.price_rs_mwh > r.cap OR p.price_rs_mwh < r.floor) "
        "ORDER BY 1, 2",
        (market, area),
    ).fetchall()
    for day, block, price, no_rule in bounds:
        if no_rule:
            rep.no_rule += 1
        else:
            rep.out_of_bounds.append((day, block, float(price)))
    return rep


@dataclass
class CurveCheck:
    market: str
    blocks: int = 0
    exact_bucket: int = 0
    within_one_bucket: int = 0
    flagged: list[tuple[date, int, float, float]] = field(default_factory=list)
    no_price: int = 0

    @property
    def share_within_tolerance(self) -> float:
        return self.within_one_bucket / self.blocks if self.blocks else 0.0


def check_curves(conn: psycopg.Connection, market: str) -> CurveCheck:
    """Does the stored curve cross in the price bucket that holds the published MCP?

    Tolerance: the crossing bucket (the first where cumulative supply reaches
    cumulative demand) is the MCP's bucket or a neighbour. Blocks outside it are
    flagged, not dropped.
    """
    out = CurveCheck(market)
    rows = conn.execute(
        """
        WITH pair AS (
            SELECT d.delivery_date, d.block, d.price_low_rs_mwh AS lo, d.price_rs_mwh AS hi,
                   d.cumulative_mw AS demand, s.cumulative_mw AS supply
            FROM clearing_curve d JOIN clearing_curve s USING (market, delivery_date, block,
                 price_rs_mwh)
            WHERE d.market = %s AND d.side = 'demand' AND s.side = 'supply'
        ), crossing AS (
            SELECT delivery_date, block, min(hi) FILTER (WHERE supply >= demand) AS cross_hi,
                   max(hi) AS top
            FROM pair GROUP BY 1, 2
        )
        SELECT c.delivery_date, c.block, coalesce(c.cross_hi, c.top), p.price_rs_mwh
        FROM crossing c LEFT JOIN price_actual p
          ON p.market = %s AND p.area = 'ALL' AND p.delivery_date = c.delivery_date
         AND p.block = c.block
        ORDER BY 1, 2
        """,
        (market, market),
    ).fetchall()
    for day, block, cross_hi, price in rows:
        if price is None:
            out.no_price += 1
            continue
        out.blocks += 1
        price_bucket_hi = max(BUCKET, math.ceil(price / BUCKET) * BUCKET)
        diff = abs(int(cross_hi) - price_bucket_hi) // BUCKET
        if diff == 0:
            out.exact_bucket += 1
        if diff <= 1:
            out.within_one_bucket += 1
        else:
            out.flagged.append((day, block, float(cross_hi), float(price)))
    return out
