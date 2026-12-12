"""Immutable raw store: bytes are saved and hashed before any parsing (invariant 3).

The backend is a local directory for now. The key layout is the future blob key,
so moving to a blob store changes only `_write` and `read`.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import psycopg


@dataclass(frozen=True)
class RawFile:
    id: int
    source: str
    url: str
    fetched_at: datetime
    sha256: str
    path: str


def raw_root() -> Path:
    default = Path(__file__).resolve().parents[3] / "data" / "raw"
    return Path(os.environ.get("IEXF_RAW_DIR", default)).resolve()


def read(raw: RawFile) -> bytes:
    return (raw_root() / raw.path).read_bytes()


def save(
    conn: psycopg.Connection,
    source: str,
    url: str,
    body: bytes,
    key_hint: str,
    fetched_at: datetime | None = None,
) -> RawFile:
    """Store the bytes and record them. The same url and content is stored once."""
    fetched_at = fetched_at or datetime.now(UTC)
    sha = hashlib.sha256(body).hexdigest()
    existing = find(conn, url, sha)
    if existing:
        return existing
    path = f"{source}/{key_hint}__{sha[:12]}"
    target = raw_root() / path
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        target.write_bytes(body)
    row = conn.execute(
        "INSERT INTO raw_file (source, url, fetched_at, sha256, path) "
        "VALUES (%s, %s, %s, %s, %s) RETURNING id",
        (source, url, fetched_at, sha, path),
    ).fetchone()
    assert row is not None
    return RawFile(row[0], source, url, fetched_at, sha, path)


def find(conn: psycopg.Connection, url: str, sha256: str | None = None) -> RawFile | None:
    """Latest stored copy of a url, optionally with a given hash."""
    sql = "SELECT id, source, url, fetched_at, sha256, path FROM raw_file WHERE url = %s"
    params: list[object] = [url]
    if sha256:
        sql += " AND sha256 = %s"
        params.append(sha256)
    row = conn.execute(sql + " ORDER BY fetched_at DESC LIMIT 1", params).fetchone()
    return RawFile(*row) if row else None


def all_files(conn: psycopg.Connection, source: str) -> list[RawFile]:
    rows = conn.execute(
        "SELECT id, source, url, fetched_at, sha256, path FROM raw_file "
        "WHERE source = %s ORDER BY fetched_at, id",
        (source,),
    ).fetchall()
    return [RawFile(*r) for r in rows]
