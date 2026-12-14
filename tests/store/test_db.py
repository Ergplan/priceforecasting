import psycopg
import pytest

from iexf import cli
from iexf.store import db
from tests.conftest import TEST_DB


def _holder() -> psycopg.Connection:
    other = db.connect(TEST_DB)
    other.execute("SELECT pg_advisory_lock(%s)", (db.JOB_LOCK,))
    return other


def test_a_second_job_waits_for_the_first_and_then_runs(conn) -> None:
    with db.job_lock(TEST_DB):
        free = db.connect(TEST_DB)
        got = free.execute("SELECT pg_try_advisory_lock(%s)", (db.JOB_LOCK,)).fetchone()
        assert got is not None and not got[0]
        free.close()
    with db.job_lock(TEST_DB, wait="1s"):  # released when the first job's block ended
        pass


def test_a_job_gives_up_after_the_wait(conn) -> None:
    other = _holder()
    try:
        with pytest.raises(psycopg.errors.LockNotAvailable), db.job_lock(TEST_DB, wait="200ms"):
            pass
    finally:
        other.close()


def test_writing_commands_take_the_lock_and_checks_do_not(conn, monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", TEST_DB)
    monkeypatch.delenv("PUBLISH_DATABASE_URL", raising=False)
    monkeypatch.setattr(db, "JOB_LOCK_WAIT", "200ms")
    other = _holder()
    try:
        with pytest.raises(psycopg.errors.LockNotAvailable):
            cli.main(["publish"])
        assert cli.main(["raw-check"]) == 0
    finally:
        other.close()
    assert cli.main(["publish"]) == 0
    assert {"daily", "cycle", "ingest", "train", "backtest"} <= cli.LOCKED
    assert not {"status", "watch", "quality", "raw-check"} & cli.LOCKED
