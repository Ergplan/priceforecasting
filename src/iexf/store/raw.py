"""Immutable raw store: bytes are saved and hashed before any parsing (invariant 3).

Bytes always go to a local directory (`IEXF_RAW_DIR`, default `data/raw/`). When
`BLOB_READ_WRITE_TOKEN` is set they also go to the private Vercel Blob store under
`raw/<path>`, before the `raw_file` row is written, so a recorded file is durable even
on a job runner whose disk is thrown away. A read takes the local copy if there is
one, else fetches it from the store and keeps it locally. Every read is checked
against the stored SHA-256. Nothing in the store is ever overwritten.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import psycopg

BLOB_PREFIX = "raw/"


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


def _blob():  # noqa: ANN202 - the SDK's sync module, or a stand-in in tests
    """The blob API when a store token is configured, else None."""
    if not os.environ.get("BLOB_READ_WRITE_TOKEN"):
        return None
    from vercel.blob import sync

    return sync


class IntegrityError(RuntimeError):
    """Stored bytes do not match the hash recorded for them."""


def _to_blob(path: str, body: bytes) -> None:
    store = _blob()
    if store is None:
        return
    key = BLOB_PREFIX + path
    try:
        head = store.head_blob(key)
    except store.BlobNotFoundError:
        store.put_blob(key, body, access="private", content_type="application/octet-stream")
        return
    if head.size != len(body):  # the key carries the hash, so this is corruption
        raise IntegrityError(f"blob {key} exists with {head.size} bytes, not {len(body)}")


def read(raw: RawFile) -> bytes:
    local = raw_root() / raw.path
    if local.exists():
        body = local.read_bytes()
    else:
        store = _blob()
        if store is None:
            raise FileNotFoundError(f"{raw.path} is not on this machine and no blob store is set")
        body = bytes(store.get_blob(BLOB_PREFIX + raw.path, access="private").body)
        local.parent.mkdir(parents=True, exist_ok=True)
        if hashlib.sha256(body).hexdigest() == raw.sha256:
            local.write_bytes(body)
    if hashlib.sha256(body).hexdigest() != raw.sha256:
        raise IntegrityError(f"{raw.path} does not match its recorded SHA-256")
    return body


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
    _to_blob(path, body)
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


def push_all(conn: psycopg.Connection) -> tuple[int, int]:
    """Copy every recorded raw file that is on this machine to the blob store.

    Returns (files checked, files missing locally). Files already in the store are
    checked by size and left as they are.
    """
    if _blob() is None:
        raise RuntimeError("BLOB_READ_WRITE_TOKEN is not set")
    rows = conn.execute(
        "SELECT id, source, url, fetched_at, sha256, path FROM raw_file ORDER BY id"
    ).fetchall()
    missing = 0
    for row in rows:
        f = RawFile(*row)
        if not (raw_root() / f.path).exists():
            missing += 1
            continue
        _to_blob(f.path, read(f))
    return len(rows) - missing, missing


def check_all(conn: psycopg.Connection) -> tuple[int, list[str], list[str]]:
    """Check every recorded raw file on this machine against its SHA-256.

    Returns (files that match, paths missing locally, paths whose bytes differ). Reads only
    the local copy: use it after moving the raw directory to a new runner.
    """
    rows = conn.execute("SELECT sha256, path FROM raw_file ORDER BY id").fetchall()
    ok, missing, bad = 0, [], []
    for sha, path in rows:
        local = raw_root() / path
        if not local.exists():
            missing.append(path)
        elif hashlib.sha256(local.read_bytes()).hexdigest() != sha:
            bad.append(path)
        else:
            ok += 1
    return ok, missing, bad
