import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from iexf.ingest import weather
from iexf.ingest.payload import ParseError
from iexf.store import load, raw

POINTS = Path(__file__).parent.parent.parent / "config/weather_points.yaml"
FIXTURE = Path(__file__).parent.parent / "fixtures" / "raw" / "open-meteo"


def test_points_and_urls() -> None:
    points, leads = weather.load_points(POINTS)
    assert leads == [1, 2, 3, 4, 5, 6, 7]
    load = [p for p in points if p.group == "load"]
    assert abs(sum(p.weight for p in load) - 1.0) < 1e-9
    url = weather.forecast_url(load, leads, date(2024, 1, 1), date(2024, 1, 2))
    assert "temperature_2m_previous_day7" in url and "timezone=GMT" in url


def test_available_at_is_on_the_late_side() -> None:
    t = datetime(2024, 6, 16, 12, tzinfo=UTC)
    assert weather.available_at(t, 0) == t + timedelta(days=7)
    assert weather.available_at(t, 2) == t - timedelta(days=2) + timedelta(hours=12)


def test_parse_real_previous_runs_response() -> None:
    points, _ = weather.load_points(POINTS)
    wind = [p for p in points if p.group == "wind"]
    rows = weather.parse((FIXTURE / "previous_runs_wind_2026-12-01.json").read_bytes(), wind)
    assert {r.point for r in rows} == {p.name for p in wind}
    assert {r.lead_days for r in rows} <= {1, 2, 3, 4, 5, 6, 7}
    assert all(r.variable == "wind_speed_100m" for r in rows)
    assert all(r.available_at < r.valid_time for r in rows)


def test_parse_real_archive_response() -> None:
    points, _ = weather.load_points(POINTS)
    solar = [p for p in points if p.group == "solar"]
    rows = weather.parse((FIXTURE / "archive_solar_2026-11-01.json").read_bytes(), solar)
    assert len(rows) == 4 * 24
    assert {r.lead_days for r in rows} == {0}
    assert {r.variable for r in rows} == {"shortwave_radiation"}
    assert all(r.available_at == r.valid_time + timedelta(days=7) for r in rows)
    assert max(r.value for r in rows) > 300  # daylight


def test_parse_errors() -> None:
    points, _ = weather.load_points(POINTS)
    wind = [p for p in points if p.group == "wind"]
    with pytest.raises(ParseError):
        weather.parse(b"<html>busy</html>", wind)
    with pytest.raises(ParseError):
        weather.parse(json.dumps({"error": True, "reason": "limit"}).encode(), wind)
    with pytest.raises(ParseError):
        weather.parse(json.dumps([{"hourly": {"time": []}}]).encode(), wind)


def test_ingest_loads_and_is_idempotent(conn) -> None:
    body = (FIXTURE / "previous_runs_wind_2026-12-01.json").read_bytes()
    points, _ = weather.load_points(POINTS)

    def fake_fetch(url: str) -> bytes:
        assert "open-meteo.com" in url
        if "wind_speed_100m" not in url:  # other groups: a valid response with no values
            n = url.split("latitude=")[1].split("&")[0].count("%2C") + 1
            return json.dumps([{"hourly": {"time": []}}] * n).encode()
        return body

    quiet = lambda _: None  # noqa: E731
    args = (conn, POINTS, date(2026, 12, 1), date(2026, 12, 1), ("forecast",), fake_fetch, quiet)
    first = weather.ingest_weather(*args)
    assert first > 0
    assert weather.ingest_weather(*args) == 0
    assert conn.execute("SELECT DISTINCT variable FROM weather").fetchall() == [
        ("wind_speed_100m",)
    ]
    # a revised value becomes available no earlier than the fetch that brought it
    revised = json.loads(body)
    key = "wind_speed_100m_previous_day1"
    revised[0]["hourly"][key][0] += 5
    points, _ = weather.load_points(POINTS)
    wind = [p for p in points if p.group == "wind"]
    later = datetime(2027, 1, 1, tzinfo=UTC)
    stored = raw.save(
        conn,
        "open-meteo",
        "https://x/rev",
        json.dumps(revised).encode(),
        "forecast/wind/rev",
        later,
    )
    payload = json.dumps(revised).encode()
    assert load.load_weather(conn, weather.parse(payload, wind), stored.id) == 1
    assert conn.execute("SELECT max(available_at) FROM weather").fetchone() == (later,)
    # and the parsed table can be rebuilt from raw
    before = conn.execute("SELECT count(*) FROM weather").fetchone()
    with conn.transaction():  # as `iexf rebuild` does: several files in one transaction
        load.clear_parsed(conn)
        weather.rebuild_weather(conn, POINTS)
    assert conn.execute("SELECT count(*) FROM weather").fetchone() == before
    with pytest.raises(Exception, match="may only be written"):
        conn.execute("DELETE FROM weather")
