import shutil
import subprocess
from datetime import datetime, timedelta

import psycopg
import pytest

from iexf.features import DataView
from iexf.forecast import cycle
from iexf.forecast import issue as fc
from iexf.ingest.iex import IST
from iexf.store import backup
from tests.conftest import TEST_DB
from tests.features.test_build import CAPS, POINTS, _curves, _prices, _weather, aggregate_weather

DAY = datetime(2024, 6, 10, 9, 5, tzinfo=IST)


@pytest.fixture(scope="module")
def view() -> DataView:
    return DataView(_prices(), aggregate_weather(_weather(), POINTS), _curves(), CAPS)


@pytest.fixture(autouse=True)
def quiet(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(cycle, "ROOT", tmp_path)
    monkeypatch.setattr(cycle, "CATCH_UP_DAYS", 2)
    monkeypatch.setattr(fc, "DEFAULT_TRAIN_DAYS", 20)  # keep training quick
    monkeypatch.setattr(fc, "TRAIN_DAYS", {"month_ahead": 60, "year_ahead": 60})
    monkeypatch.delenv("SMTP_URL", raising=False)


def _count(conn) -> int:
    return conn.execute("SELECT count(*) FROM forecast").fetchone()[0]


def test_daily_is_idempotent_and_catches_up_a_missed_day(conn, view) -> None:
    load = lambda _c: view  # noqa: E731
    first = cycle.daily(conn, DAY, load)
    issued = [i for i in first["issues"] if i["status"] == "issued"]
    assert len(issued) == 3 * 4  # today and two catch-up days, 2 markets x 2 horizons
    assert sum("late_hours" in i for i in issued) == 8  # the two earlier days are marked late
    n = _count(conn)
    again = cycle.daily(conn, DAY + timedelta(minutes=30), load)
    assert {i["status"] for i in again["issues"]} == {"already issued"} and _count(conn) == n
    # the 11th is missed entirely; the run on the 12th makes both, once
    later = cycle.daily(conn, DAY + timedelta(days=2), load)
    made = [i for i in later["issues"] if i["status"] == "issued"]
    assert len(made) == 8 and {i["issue_time"][:10] for i in made} == {"2024-06-11", "2024-06-12"}
    assert conn.execute(
        "SELECT count(DISTINCT issue_time) FROM forecast WHERE market='DAM' AND horizon='day_ahead'"
    ).fetchone() == (5,)
    runs = conn.execute("SELECT job, ok FROM job_run ORDER BY id").fetchall()
    assert runs == [("daily", True)] * 3


def test_stale_input_gives_a_flagged_forecast_and_an_alert(conn, view) -> None:
    # the synthetic weather forecast covers a third of the target hours: a stale input
    out = cycle.daily(conn, DAY, lambda _c: view)
    day_ahead = [i for i in out["issues"] if i["horizon"] == "day_ahead"]
    assert all(i["degraded"] for i in day_ahead)
    assert any("weather forecast missing" in r for i in day_ahead for r in i["reasons"])
    assert conn.execute(
        "SELECT bool_and(degraded_flag) FROM forecast WHERE horizon = 'day_ahead'"
    ).fetchone() == (True,)
    kinds = {k for (k,) in conn.execute("SELECT DISTINCT kind FROM alert")}
    assert {"degraded", "stale_data"} <= kinds
    assert "prices DAM" in out["failed_checks"]  # nothing is in price_actual in this test


def test_an_issue_that_cannot_be_made_is_recorded_as_missed(conn, view, monkeypatch) -> None:
    def refuse(*_a, **_k):
        raise ValueError("96 target blocks for DAM are already published")

    monkeypatch.setattr(fc, "issue", refuse)
    monkeypatch.setattr(cycle, "CATCH_UP_DAYS", 0)
    out = cycle.daily(conn, DAY, lambda _c: view)
    assert {i["status"] for i in out["issues"]} == {"missed"} and _count(conn) == 0
    assert conn.execute(
        "SELECT count(*) FROM alert WHERE kind = 'missed_issue' AND subject LIKE '%not issued%'"
    ).fetchone() == (4,)
    assert conn.execute("SELECT ok FROM job_run").fetchone() == (False,)


def test_cycle_issues_all_horizons_and_writes_the_report(conn, view, tmp_path) -> None:
    notes = ["DAM day_ahead: lgbm refused, test"]
    out = cycle.cycle(conn, DAY, lambda _c: view, None, lambda _c, _v: notes, tmp_path / "cycles")
    assert len(out["issues"]) == 8 and {i["status"] for i in out["issues"]} == {"issued"}
    horizons = {h for (h,) in conn.execute("SELECT DISTINCT horizon FROM forecast")}
    assert horizons == {"day_ahead", "week_ahead", "month_ahead", "year_ahead"}
    text = (tmp_path / "cycles" / "2024-06-10.md").read_text()
    assert "# Cycle report 2024-06-10" in text and "lgbm refused" in text
    assert "| DAM | year_ahead | issued |" in text and "none (baseline issued)" in text
    with pytest.raises(ValueError, match="at or after the scheduled issue time"):
        cycle.cycle(conn, DAY.replace(hour=7), lambda _c: view)


@pytest.mark.skipif(shutil.which("pg_dump") is None, reason="pg_dump not installed")
def test_restore_from_backup_into_a_scratch_database(conn, view, tmp_path) -> None:
    cycle.daily(conn, DAY, lambda _c: view)
    counts = "SELECT (SELECT count(*) FROM forecast), (SELECT count(*) FROM model_artifact)"
    before = conn.execute(counts).fetchone()
    path = backup.dump(TEST_DB, tmp_path)
    scratch = TEST_DB.rsplit("/", 1)[0] + "/iexf_restore_test"
    conn.execute("DROP DATABASE IF EXISTS iexf_restore_test")
    conn.execute("CREATE DATABASE iexf_restore_test")
    try:
        backup.restore(path, scratch)
        with psycopg.connect(scratch, autocommit=True) as c:
            assert c.execute(counts).fetchone() == before and before[0] > 0
            with pytest.raises(psycopg.errors.RaiseException, match="immutable"):
                c.execute("DELETE FROM forecast")  # the triggers came back with the data
    finally:
        conn.execute("DROP DATABASE IF EXISTS iexf_restore_test")
    assert subprocess.run(["pg_restore", "--list", str(path)], capture_output=True).returncode == 0


def test_a_failed_refresh_is_recorded_and_the_forecast_is_still_issued(conn, view) -> None:
    def refresh(_conn) -> None:
        raise RuntimeError("weather: source refused the request (429); stopping")

    out = cycle.daily(conn, DAY, lambda _c: view, refresh)
    assert "429" in out["refresh_error"]
    assert any(i["status"] == "issued" for i in out["issues"]) and _count(conn) > 0
    assert conn.execute(
        "SELECT count(*) FROM alert WHERE subject = 'data refresh failed' AND body LIKE '%%429%%'"
    ).fetchone() == (1,)
    assert conn.execute("SELECT summary->>'refresh_error' FROM job_run").fetchone()[0]


def test_a_short_horizon_issue_is_not_made_once_its_outcome_is_published(
    conn, view, monkeypatch
) -> None:
    from tests.monitor.test_status import load_prices

    # results for the 11th (the day-ahead target of the issue on the 10th) are in the store
    load_prices(conn, (DAY + timedelta(days=1)).date(), (DAY + timedelta(days=1)).date(), ("DAM",))
    monkeypatch.setattr(cycle, "CATCH_UP_DAYS", 0)
    out = cycle.daily(conn, DAY + timedelta(hours=10), lambda _c: view)
    by = {(i["market"], i["horizon"]): i for i in out["issues"]}
    assert by[("DAM", "day_ahead")]["status"] == "missed"
    assert "already published" in by[("DAM", "day_ahead")]["why"]
    assert by[("GDAM", "day_ahead")]["status"] == "issued"  # its results are not out
    assert by[("DAM", "week_ahead")]["status"] == "issued"  # first target is the 12th
    assert conn.execute(
        "SELECT count(*) FROM forecast WHERE market = 'DAM' AND horizon = 'day_ahead'"
    ).fetchone() == (0,)
