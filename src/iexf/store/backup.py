"""Database backup and restore with pg_dump and pg_restore (custom format)."""

from __future__ import annotations

import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from psycopg.conninfo import conninfo_to_dict

_ENV = {
    "host": "PGHOST",
    "port": "PGPORT",
    "user": "PGUSER",
    "password": "PGPASSWORD",
    "dbname": "PGDATABASE",
    "sslmode": "PGSSLMODE",
}


def _run(tool: str, args: list[str], database_url: str) -> None:
    """Run a PostgreSQL client tool with the connection passed through the environment,
    so the password is never on a command line or in an error message."""
    env = dict(os.environ)
    for key, value in conninfo_to_dict(database_url).items():
        if key in _ENV and value is not None:
            env[_ENV[key]] = str(value)
    proc = subprocess.run([tool, *args], env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"{tool} failed with exit code {proc.returncode}: {proc.stderr[-500:]}")


def dump(database_url: str, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"iexf-{datetime.now(UTC):%Y%m%dT%H%MZ}.dump"
    _run("pg_dump", ["--format=custom", "--no-owner", f"--file={path}"], database_url)
    return path


def restore(dump_path: Path, database_url: str) -> None:
    """Restore into an empty database. Never point this at the live database."""
    target = conninfo_to_dict(database_url).get("dbname")
    _run(
        "pg_restore",
        ["--no-owner", "--exit-on-error", f"--dbname={target}", str(dump_path)],
        database_url,
    )


def to_blob(path: Path) -> str | None:
    """Copy a dump to the private blob store under `backups/`; None with no store set."""
    from iexf.store import raw

    store = raw._blob()
    if store is None:
        return None
    key = f"backups/{path.name}"
    with path.open("rb") as body:
        store.put_blob(
            key,
            body,
            access="private",
            content_length=path.stat().st_size,
            content_type="application/octet-stream",
        )
    return key
