"""Database backup and restore with pg_dump and pg_restore (custom format)."""

from __future__ import annotations

import subprocess
from datetime import UTC, datetime
from pathlib import Path


def dump(database_url: str, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"iexf-{datetime.now(UTC):%Y%m%dT%H%MZ}.dump"
    subprocess.run(
        ["pg_dump", "--format=custom", "--no-owner", f"--file={path}", database_url], check=True
    )
    return path


def restore(dump_path: Path, database_url: str) -> None:
    """Restore into an empty database. Never point this at the live database."""
    subprocess.run(
        ["pg_restore", "--no-owner", "--exit-on-error", f"--dbname={database_url}", str(dump_path)],
        check=True,
    )
