from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest

from iexf.ingest.iex import IST, assumed_available_at
from iexf.monitor import alert, status
from iexf.registry import registry
from iexf.store import load, raw

NOW = datetime(2024, 6, 15, 10, 0, tzinfo=IST)


def load_prices(conn, first: date, last: date, markets=("DAM", "GDAM", "RTM")) -> None:
    stored = raw.save(conn, "test", f"https://example/{first}-{last}", b"x", f"t/{first}{last}")
    rows = []
    day = first
    while day <= last:
        for market in markets:
            for block in range(1, 97):
                rows.append(
                    load.PriceRow(
                        market,
                        "ALL",
                        day,
                        block,
                        Decimal(3000 + 10 * block),
                        Decimal(5000),
                        Decimal(5000),
                        Decimal(8000),
                        Decimal(7000),
                        False,
                        None,
                        assumed_available_at(market, day, block),
                        "assumed",
                    )
                )
        day += timedelta(days=1)
    load.load_prices(conn, rows, stored.id)


def add_forecast(
    conn,
    market: str,
    horizon: str,
    issue: datetime,
    day: date,
    value: float,
    degraded: bool = False,
    created: datetime | None = None,
) -> None:
    registry.register_version(
        conn,
        version_id="v1",
        market=market,
        horizon=horizon,
        family="seasonal_naive",
        trained_at=issue,
        train_from=None,
        train_to=None,
        train_rows=0,
        feature_set_hash="x",
        code_commit=None,
        metrics={},
        artifact_path="none",
    )
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO forecast (issue_time, market, delivery_date, block, horizon, quantile,"
            " value, model_version, data_snapshot_id, degraded_flag, created_at) "
            "VALUES (%s,%s,%s,%s,%s,0.5,%s,'v1','s',%s,%s)",
            [
                (issue, market, day, b, horizon, value + 10 * b, degraded, created or issue)
                for b in range(1, 97)
            ],
        )


def test_freshness_follows_the_publication_schedule(conn) -> None:
    assert not any(c.ok for c in status.freshness(conn, NOW))  # nothing loaded
    load_prices(conn, date(2024, 6, 1), date(2024, 6, 14))
    by_name = {c.name: c for c in status.freshness(conn, NOW)}
    assert not by_name["prices DAM"].ok and "2024-06-14" in by_name["prices DAM"].detail
    assert by_name["prices RTM"].ok  # RTM may be one day behind
    load_prices(conn, date(2024, 6, 15), date(2024, 6, 15), markets=("DAM", "GDAM"))
    by_name = {c.name: c for c in status.freshness(conn, NOW)}
    assert by_name["prices DAM"].ok and by_name["prices GDAM"].ok
    assert not by_name["weather forecast"].ok and by_name["weather forecast"].kind == "stale_data"


def test_dead_man_check_flags_a_horizon_that_stopped_issuing(conn) -> None:
    assert not any(c.ok for c in status.dead_man(conn, NOW))
    add_forecast(conn, "DAM", "day_ahead", NOW - timedelta(hours=1), date(2024, 6, 16), 3000)
    checks = {c.name: c.ok for c in status.dead_man(conn, NOW)}
    assert checks["DAM day_ahead"] and not checks["GDAM day_ahead"]
    assert not {c.name: c.ok for c in status.dead_man(conn, NOW + timedelta(hours=30))}[
        "DAM day_ahead"
    ]


def test_tracking_and_drift_alarm(conn) -> None:
    load_prices(conn, date(2024, 5, 20), date(2024, 6, 15), markets=("DAM", "GDAM"))
    # the synthetic price is the same every day, so the naive error is 0: make it differ
    stored = raw.save(conn, "test", "https://example/rev", b"y", "t/rev")
    rows = [
        load.PriceRow(
            "DAM",
            "ALL",
            date(2024, 6, 1) + timedelta(days=d),
            b,
            Decimal(3400 + 10 * b),
            Decimal(5000),
            Decimal(5000),
            Decimal(8000),
            Decimal(7000),
            False,
            None,
            NOW - timedelta(days=30),
            "assumed",
        )
        for d in range(8, 15)
        for b in range(1, 97)
    ]
    load.load_prices(conn, rows, stored.id)  # 9 to 15 June now clear 400 higher
    for d in range(9, 16):
        day = date(2024, 6, d)
        issue = datetime(2024, 6, d - 1, 9, 0, tzinfo=IST)
        add_forecast(conn, "DAM", "day_ahead", issue, day, 3350)  # 50 off; naive is 400 or 0 off
    t = status.tracking(conn, NOW)
    assert len(t) == 1 and t[0]["blocks"] == 7 * 96 and t[0]["mae"] == pytest.approx(50)
    assert t[0]["naive_mae"] == pytest.approx(400)
    assert [c.ok for c in status.drift(conn, NOW)] == [True]
    for d in range(9, 16):  # GDAM: forecasts far worse than the naive
        add_forecast(
            conn,
            "GDAM",
            "day_ahead",
            datetime(2024, 6, d - 1, 9, 0, tzinfo=IST),
            date(2024, 6, d),
            9000,
        )
    drift = {c.name: c for c in status.drift(conn, NOW)}
    assert drift["DAM day_ahead"].ok and "GDAM day_ahead" not in drift  # naive MAE 0: no ratio


def test_alert_is_recorded_even_when_email_is_not_configured(conn, monkeypatch) -> None:
    monkeypatch.delenv("SMTP_URL", raising=False)
    assert alert.raise_alert(conn, "drift", "DAM day_ahead", "relative MAE 1.2") is False
    assert conn.execute("SELECT kind, emailed FROM alert").fetchall() == [("drift", False)]
    sent = []
    monkeypatch.setattr(alert, "_send_email", lambda s, b: sent.append(s) or True)
    assert alert.raise_alert(conn, "stale_data", "prices DAM", "old") is True and sent


def test_a_forecast_written_after_its_outcome_was_published_is_not_scored(conn) -> None:
    load_prices(conn, date(2024, 6, 1), date(2024, 6, 15), markets=("DAM",))
    day = date(2024, 6, 14)
    issue = datetime(2024, 6, 13, 9, 0, tzinfo=IST)
    # written the evening of the 13th, after the results for the 14th came out at 16:00
    add_forecast(conn, "DAM", "day_ahead", issue, day, 3000, created=issue + timedelta(hours=10))
    assert status.tracking(conn, NOW) == []


def test_alert_text_is_stored_without_credentials(conn, monkeypatch) -> None:
    monkeypatch.delenv("SMTP_URL", raising=False)
    alert.raise_alert(
        conn,
        "stale_data",
        "refresh failed",
        "GET https://example.test/v1?lat=1&apikey=SECRET123 and postgresql://u:PW9@host/db",
    )
    body = conn.execute("SELECT body FROM alert").fetchone()[0]
    assert "SECRET123" not in body and "PW9" not in body and "apikey=***" in body
