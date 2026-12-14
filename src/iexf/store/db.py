"""Database connection and migrations."""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import psycopg

MIGRATIONS = Path(__file__).parent / "migrations"
JOB_LOCK = 0x1E7F  # advisory lock key shared by every job that writes or trains
JOB_LOCK_WAIT = "6h"


def connect(url: str | None = None) -> psycopg.Connection:
    url = url or os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set")
    # autocommit, so every conn.transaction() block is a real transaction that commits
    # on exit: SET LOCAL in the writer path cannot outlive it, and a failed run keeps
    # everything committed before the failure.
    return psycopg.connect(url, autocommit=True)


def migrate(conn: psycopg.Connection) -> list[str]:
    """Apply migrations not yet applied, in filename order. Returns the names applied."""
    with conn.transaction():
        conn.execute(
            "CREATE TABLE IF NOT EXISTS schema_migration "
            "(name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())"
        )
        done = {r[0] for r in conn.execute("SELECT name FROM schema_migration")}
        applied = []
        for path in sorted(MIGRATIONS.glob("*.sql")):
            if path.name not in done:
                conn.execute(path.read_text())  # type: ignore[arg-type]
                conn.execute("INSERT INTO schema_migration (name) VALUES (%s)", (path.name,))
                applied.append(path.name)
    return applied


@contextmanager
def job_lock(url: str | None = None, wait: str | None = None) -> Iterator[None]:
    """Hold the job lock for the block: one ingestion, training or issuing job at a time.

    A second job waits for the first (up to `wait`, then fails), as GitHub's concurrency
    group did, so it works the same under launchd, Actions or a person at a terminal. The
    lock is held by its own connection and released when that connection closes, also
    when the process dies. Advisory locks are per database, so tests never meet a job.
    """
    with connect(url) as conn:
        conn.execute("SELECT set_config('lock_timeout', %s, false)", (wait or JOB_LOCK_WAIT,))
        conn.execute("SELECT pg_advisory_lock(%s)", (JOB_LOCK,))
        yield
