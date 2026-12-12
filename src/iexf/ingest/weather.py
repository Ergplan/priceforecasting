"""Open weather data from Open-Meteo: reanalysis actuals and past forecasts as issued."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode

import psycopg
import yaml

from iexf.ingest.iex import Fetcher
from iexf.ingest.payload import ParseError
from iexf.store import load, raw

ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
PREVIOUS_RUNS = "https://previous-runs-api.open-meteo.com/v1/forecast"
FORECAST = "https://api.open-meteo.com/v1/forecast"
# Both delays are assumptions on the late side (KNOWN-GAPS 24), not observations.
# Reanalysis is published about five days behind real time; seven is used.
ACTUAL_DELAY = timedelta(days=7)
# A run "N days before" exists about N*24h before the valid time; twelve hours are
# allowed for the run to be computed and published.
RUN_DELAY = timedelta(hours=12)


@dataclass(frozen=True)
class Point:
    name: str
    group: str
    lat: float
    lon: float
    weight: float
    variables: tuple[str, ...]


def load_points(path: Path) -> tuple[list[Point], list[int]]:
    spec = yaml.safe_load(path.read_text())
    points = [
        Point(name, group, p["lat"], p["lon"], p["weight"], tuple(g["variables"]))
        for group, g in spec["groups"].items()
        for name, p in g["points"].items()
    ]
    return points, list(spec["forecast_lead_days"])


def _url(base: str, pts: list[Point], hourly: list[str], start: date, end: date) -> str:
    query = urlencode(
        {
            "latitude": ",".join(str(p.lat) for p in pts),
            "longitude": ",".join(str(p.lon) for p in pts),
            "hourly": ",".join(hourly),
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "timezone": "GMT",
        }
    )
    return f"{base}?{query}"


def actual_url(pts: list[Point], start: date, end: date) -> str:
    return _url(ARCHIVE, pts, list(pts[0].variables), start, end)


def forecast_url(pts: list[Point], leads: list[int], start: date, end: date) -> str:
    hourly = [f"{v}_previous_day{n}" for v in pts[0].variables for n in leads]
    return _url(PREVIOUS_RUNS, pts, hourly, start, end)


def available_at(valid: datetime, lead_days: int) -> datetime:
    if lead_days == 0:
        return valid + ACTUAL_DELAY
    return valid - timedelta(days=lead_days) + RUN_DELAY


def parse(body: bytes, pts: list[Point]) -> list[load.WeatherRow]:
    """Parse an Open-Meteo response for `pts` (same order as requested). Nulls are skipped."""
    try:
        data = json.loads(body)
    except json.JSONDecodeError as exc:
        raise ParseError("weather response is not JSON") from exc
    if isinstance(data, dict):
        if data.get("error"):
            raise ParseError(f"weather source error: {data.get('reason')}")
        data = [data]
    if len(data) != len(pts):
        raise ParseError(f"expected {len(pts)} locations, got {len(data)}")
    rows = []
    for point, loc in zip(pts, data, strict=True):
        hourly = loc.get("hourly")
        if not hourly or "time" not in hourly:
            raise ParseError("weather response has no hourly block")
        times = [datetime.fromisoformat(t).replace(tzinfo=UTC) for t in hourly["time"]]
        for key, values in hourly.items():
            if key == "time":
                continue
            variable, _, lead = key.partition("_previous_day")
            lead_days = int(lead) if lead else 0
            for t, v in zip(times, values, strict=True):
                if v is not None:
                    rows.append(
                        load.WeatherRow(
                            point.name,
                            variable,
                            t,
                            lead_days,
                            float(v),
                            available_at(t, lead_days),
                        )
                    )
    return rows


def _chunks(start: date, end: date, days: int) -> list[tuple[date, date]]:
    out = []
    while start <= end:
        stop = min(start + timedelta(days=days - 1), end)
        out.append((start, stop))
        start = stop + timedelta(days=1)
    return out


def ingest_weather(
    conn: psycopg.Connection,
    points_file: Path,
    start: date,
    end: date,
    kinds: tuple[str, ...] = ("actual", "forecast"),
    fetch: Callable[[str], bytes] | None = None,
    log: Callable[[str], None] = print,
    chunk_days: int = 92,
) -> int:
    """Fetch, store raw, parse and load. A chunk whose page is stored and settled is reused."""
    fetch = fetch or Fetcher(pause_s=6.0).get
    points, leads = load_points(points_file)
    total = 0
    for group in sorted({p.group for p in points}):
        pts = [p for p in points if p.group == group]
        for a, b in _chunks(start, end, chunk_days):
            for kind in kinds:
                url = actual_url(pts, a, b) if kind == "actual" else forecast_url(pts, leads, a, b)
                stored = raw.find(conn, url)
                settle = b + (timedelta(days=8) if kind == "actual" else timedelta(days=1))
                if stored is None or stored.fetched_at.date() < settle:
                    body = fetch(url)
                    with conn.transaction():
                        stored = raw.save(conn, "open-meteo", url, body, f"{kind}/{group}/{a}_{b}")
                rows = parse(raw.read(stored), pts)
                n = load.load_weather(conn, rows, stored.id)
                total += n
                log(f"weather {kind} {group} {a}..{b}: {len(rows)} values, {n} written")
    return total


def rebuild_weather(conn: psycopg.Connection, points_file: Path) -> int:
    """Re-parse every stored weather response, oldest first."""
    points, _ = load_points(points_file)
    total = 0
    for stored in raw.all_files(conn, "open-meteo"):
        group = stored.path.split("/")[2]
        pts = [p for p in points if p.group == group]
        total += load.load_weather(conn, parse(raw.read(stored), pts), stored.id)
    return total
