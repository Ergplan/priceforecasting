"""Health of the system: data freshness, the dead-man check on issues, and drift."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import cache
from pathlib import Path

import psycopg
import yaml

from iexf.ingest.iex import IST

ROOT = Path(__file__).resolve().parents[3]
MARKETS = ("DAM", "GDAM")


@cache
def spec() -> dict:
    return yaml.safe_load((ROOT / "config/monitor.yaml").read_text())


@dataclass(frozen=True)
class Check:
    kind: str  # stale_data | missed_issue | drift
    name: str
    ok: bool
    detail: str


def freshness(conn: psycopg.Connection, now: datetime) -> list[Check]:
    """Is each source as recent as its publication schedule allows?"""
    f = spec()["freshness"]
    today = now.astimezone(IST).date()
    out = []
    for market, lag in f["price_lag_days"].items():
        row = conn.execute(
            "SELECT max(delivery_date) FROM (SELECT delivery_date FROM price_actual "
            "WHERE market = %s AND area = 'ALL' GROUP BY 1 HAVING count(*) = 96) d",
            (market,),
        ).fetchone()
        latest = row[0] if row else None
        need = today - timedelta(days=lag)
        out.append(
            Check(
                "stale_data",
                f"prices {market}",
                latest is not None and latest >= need,
                f"newest complete day {latest}, expected {need} or later",
            )
        )
    for name, is_forecast, limit in (
        ("weather forecast", True, timedelta(hours=f["weather_forecast_max_age_hours"])),
        ("weather actual", False, timedelta(days=f["weather_actual_max_age_days"])),
    ):
        row = conn.execute(
            "SELECT max(available_at) FROM weather "
            "WHERE (lead_days > 0) = %s AND available_at <= %s",
            (is_forecast, now),
        ).fetchone()
        latest = row[0] if row else None
        ok = latest is not None and now - latest <= limit
        out.append(Check("stale_data", name, ok, f"newest data from {latest}, limit {limit}"))
    return out


def dead_man(conn: psycopg.Connection, now: datetime) -> list[Check]:
    """Has every market and horizon issued recently enough?"""
    out = []
    for horizon, hours in spec()["issue_max_age_hours"].items():
        for market in MARKETS:
            row = conn.execute(
                "SELECT max(issue_time) FROM forecast WHERE market = %s AND horizon = %s",
                (market, horizon),
            ).fetchone()
            latest = row[0] if row else None
            ok = latest is not None and now - latest <= timedelta(hours=hours)
            out.append(
                Check(
                    "missed_issue",
                    f"{market} {horizon}",
                    ok,
                    f"newest issue {latest}, allowed age {hours} h",
                )
            )
    return out


TRACK_SQL = """
WITH issued AS (
    SELECT f.market, f.horizon, f.delivery_date, f.block, f.value AS p50, f.degraded_flag,
           f.created_at,
           (f.delivery_date - (f.issue_time AT TIME ZONE 'Asia/Kolkata')::date) AS lead
    FROM forecast f
    WHERE f.quantile = 0.5 AND f.scenario = 'base' AND f.area = 'MKT'
      AND f.horizon IN ('day_ahead', 'week_ahead')
      AND f.delivery_date > %(since)s AND f.delivery_date <= %(until)s
)
SELECT i.market, i.horizon, count(*) AS blocks,
       avg(abs(i.p50 - a.price_rs_mwh)) AS mae,
       avg(abs(n.price_rs_mwh - a.price_rs_mwh)) AS naive_mae,
       avg(i.degraded_flag::int) AS degraded_share
FROM issued i
JOIN price_actual a ON a.market = i.market AND a.area = 'ALL'
 AND a.delivery_date = i.delivery_date AND a.block = i.block
 AND i.created_at <= a.available_at  -- only forecasts written before the outcome was public
JOIN price_actual n ON n.market = i.market AND n.area = 'ALL' AND n.block = i.block
 AND n.delivery_date = i.delivery_date - CASE WHEN i.lead <= 7 THEN 7 ELSE 14 END
GROUP BY 1, 2 ORDER BY 1, 2
"""


def tracking(conn: psycopg.Connection, now: datetime) -> list[dict]:
    """Issued short-horizon forecasts against outcomes over the trailing window.

    The naive reference is the same block on the latest same weekday that was
    available at the issue: 7 days before delivery, 14 for the eighth lead day.
    """
    days = spec()["drift"]["window_days"]
    until = now.astimezone(IST).date()
    rows = conn.execute(
        TRACK_SQL, {"since": until - timedelta(days=days), "until": until}
    ).fetchall()
    out = []
    for market, horizon, blocks, mae, naive_mae, degraded in rows:
        rmae = float(mae) / float(naive_mae) if naive_mae else None
        out.append(
            {
                "market": market,
                "horizon": horizon,
                "blocks": blocks,
                "mae": float(mae),
                "naive_mae": float(naive_mae),
                "rmae": rmae,
                "degraded_share": float(degraded),
            }
        )
    return out


def drift(conn: psycopg.Connection, now: datetime) -> list[Check]:
    """Issued forecasts against the baseline over the trailing window.

    The limit is the champion's backtest relative MAE times `rmae_factor`, never above
    `rmae_ceiling`: a horizon whose backtest is close to the baseline is not in permanent
    alarm, and one that is far ahead of it alarms well before it reaches the baseline.
    """
    from iexf.registry import registry

    d = spec()["drift"]
    out = []
    for t in tracking(conn, now):
        if t["blocks"] < d["min_blocks"] or t["rmae"] is None:
            continue
        champ = registry.champion(conn, t["market"], t["horizon"])
        expected = float(champ["value"]) if champ else 1.0
        limit = min(expected * d["rmae_factor"], d["rmae_ceiling"])
        out.append(
            Check(
                "drift",
                f"{t['market']} {t['horizon']}",
                t["rmae"] <= limit,
                f"relative MAE {t['rmae']:.3f} over {t['blocks']} blocks in "
                f"{d['window_days']} days, limit {limit:.3f} (backtest {expected:.3f})",
            )
        )
    return out


def all_checks(conn: psycopg.Connection, now: datetime) -> list[Check]:
    return [*freshness(conn, now), *dead_man(conn, now), *drift(conn, now)]
