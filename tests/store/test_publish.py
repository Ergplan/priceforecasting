"""Publishing the web's tables from the job database to the web database."""

from collections.abc import Iterator
from datetime import UTC, date, datetime
from decimal import Decimal

import psycopg
import pytest

from iexf.store import load, publish, raw
from tests.conftest import TEST_DB
from tests.registry.test_registry import add_run

T = datetime(2026, 12, 13, 4, 30, tzinfo=UTC)


@pytest.fixture
def web(conn) -> Iterator[psycopg.Connection]:
    """A second, empty database: the same server, schema `pub`."""
    conn.execute("DROP SCHEMA IF EXISTS pub CASCADE; CREATE SCHEMA pub")
    with psycopg.connect(TEST_DB, autocommit=True, options="-c search_path=pub") as c:
        yield c
    conn.execute("DROP SCHEMA pub CASCADE")


def _price(conn, day: date, price: str) -> None:
    f = raw.save(conn, "iex", f"https://x/{day}/{price}", price.encode(), f"dam/{day}")
    at = datetime(2026, 1, 1, tzinfo=UTC)
    rows = [
        load.PriceRow(
            "DAM", "ALL", day, b, Decimal(price), None, None, None, None, None, None, at, "assumed"
        )
        for b in range(1, 97)
    ]
    load.load_prices(conn, rows, f.id)


def _forecast(conn, issue: datetime, version: str) -> None:
    rows = [
        (issue, "DAM", date(2026, 12, 14), b, "day_ahead", q, 4000, version, "snap", False, s)
        for b in (1, 2)
        for q in (0.1, 0.5, 0.9)
        for s in ("base", "high_demand")
    ]
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO forecast (issue_time, market, delivery_date, block, horizon, quantile, "
            "value, model_version, data_snapshot_id, degraded_flag, scenario) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            rows,
        )


def _version(conn, vid: str) -> None:
    conn.execute(
        "INSERT INTO model_version (id, market, area, horizon, family, trained_at, train_from, "
        "train_to, train_rows, feature_set_hash, code_commit, metrics, artifact_path) VALUES "
        "(%s, 'DAM', 'MKT', 'day_ahead', 'lgbm', %s, %s, %s, 10, 'h', 'c', '{}', 'db')",
        (vid, T, T, T),
    )


def _count(c, table: str, where: str = "TRUE") -> int:
    row = c.execute(f"SELECT count(*) FROM {table} WHERE {where}").fetchone()
    assert row is not None
    return row[0]


def test_publish_copies_what_is_new_and_nothing_twice(conn, web) -> None:
    _price(conn, date(2026, 12, 12), "3000")
    _version(conn, "v1")
    _forecast(conn, T, "v1")
    add_run(conn, "b", "seasonal_naive", 1.0)
    add_run(conn, "g", "lgbm", 0.6)
    conn.execute(
        "INSERT INTO champion (market, horizon, family, backtest_run_id, baseline_run_id, "
        "primary_metric, value, baseline_value, reason) "
        "VALUES ('DAM','day_ahead','lgbm','g','b','rmae',0.6,1.0,'t')"
    )
    first = publish.publish(conn, web)
    assert first["price_actual"] == 96 and first["raw_file"] == 1
    assert first["model_version"] == 1 and first["champion"] == 1
    assert first["backtest_run"] == 2 and first["backtest_metric"] == 4
    # every base row, and P50 only of the other scenario
    assert first["forecast"] == 6 + 2
    assert _count(web, "forecast", "scenario = 'high_demand' AND quantile <> 0.50") == 0

    again = publish.publish(conn, web)
    assert all(n == 0 for n in again.values()), again

    # a new day, a revised price, a new issue: only those move
    _price(conn, date(2026, 12, 13), "3100")
    _price(conn, date(2026, 12, 12), "3050")  # the exchange revised it
    _forecast(conn, T.replace(day=14), "v1")
    later = publish.publish(conn, web)
    assert later["price_actual"] == 2 * 96 and later["forecast"] == 8
    row = web.execute(
        "SELECT price_rs_mwh FROM price_actual WHERE delivery_date = '2026-12-12' AND block = 1"
    ).fetchone()
    assert row is not None and row[0] == Decimal("3050")
    with pytest.raises(psycopg.errors.RaiseException):
        web.execute("DELETE FROM forecast")


def test_publish_refuses_a_target_with_other_columns(conn, web) -> None:
    publish.publish(conn, web)
    web.execute("ALTER TABLE state_month ADD COLUMN extra int")
    with pytest.raises(RuntimeError, match="different columns"):
        publish.publish(conn, web)
