"""The raw store: local copy, private Blob copy, and integrity on every read."""

import hashlib
from dataclasses import dataclass

import pytest

from iexf.store import raw


class _NotFound(Exception):
    pass


@dataclass
class _Head:
    size: int


@dataclass
class _Got:
    body: bytes


class FakeBlob:
    """Stands in for `vercel.blob.sync`: a dict of private blobs that refuses overwrites."""

    BlobNotFoundError = _NotFound

    def __init__(self) -> None:
        self.blobs: dict[str, bytes] = {}
        self.puts = 0

    def head_blob(self, key: str) -> _Head:
        if key not in self.blobs:
            raise _NotFound(key)
        return _Head(len(self.blobs[key]))

    def put_blob(self, key: str, body, *, access: str, content_type: str, **_: object) -> None:
        assert access == "private" and key not in self.blobs
        self.blobs[key] = body.read() if hasattr(body, "read") else bytes(body)
        self.puts += 1

    def get_blob(self, key: str, *, access: str) -> _Got:
        assert access == "private"
        return _Got(self.blobs[key])


@pytest.fixture
def store(monkeypatch) -> FakeBlob:
    fake = FakeBlob()
    monkeypatch.setattr(raw, "_blob", lambda: fake)
    return fake


def test_without_a_token_bytes_stay_local(conn, monkeypatch) -> None:
    monkeypatch.delenv("BLOB_READ_WRITE_TOKEN", raising=False)
    assert raw._blob() is None
    f = raw.save(conn, "iex", "https://x/1", b"abc", "dam/1")
    assert raw.read(f) == b"abc" and f.sha256 == hashlib.sha256(b"abc").hexdigest()
    (raw.raw_root() / f.path).unlink()
    with pytest.raises(FileNotFoundError, match="no blob store"):
        raw.read(f)


def test_bytes_go_to_the_store_once_before_the_row(conn, store: FakeBlob) -> None:
    f = raw.save(conn, "iex", "https://x/1", b"abc", "dam/1")
    assert store.blobs == {"raw/" + f.path: b"abc"} and store.puts == 1
    # the same content again, under another url: same key, not uploaded twice
    g = raw.save(conn, "iex", "https://x/2", b"abc", "dam/1")
    assert g.path == f.path and store.puts == 1
    # an upload that fails leaves no row pointing at missing bytes
    store.put_blob = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("store down"))  # type: ignore[method-assign]
    with pytest.raises(RuntimeError, match="store down"):
        raw.save(conn, "iex", "https://x/3", b"xyz", "dam/3")
    assert raw.find(conn, "https://x/3") is None


def test_a_runner_without_the_file_reads_it_from_the_store(conn, store: FakeBlob) -> None:
    f = raw.save(conn, "grid-india", "file:a.pdf", b"%PDF-1.7", "monthly/a.pdf")
    local = raw.raw_root() / f.path
    local.unlink()
    assert raw.read(f) == b"%PDF-1.7" and local.read_bytes() == b"%PDF-1.7"


def test_corrupt_bytes_are_refused(conn, store: FakeBlob) -> None:
    f = raw.save(conn, "iex", "https://x/1", b"abc", "dam/1")
    (raw.raw_root() / f.path).write_bytes(b"abd")
    with pytest.raises(raw.IntegrityError, match="SHA-256"):
        raw.read(f)
    (raw.raw_root() / f.path).unlink()
    store.blobs["raw/" + f.path] = b"abd"
    with pytest.raises(raw.IntegrityError):
        raw.read(f)
    assert not (raw.raw_root() / f.path).exists()  # a bad download is not cached
    other = b"different length"
    with pytest.raises(raw.IntegrityError, match="exists with"):
        raw._to_blob(f.path, other)


def test_push_all_copies_local_files_once(conn, store: FakeBlob, monkeypatch) -> None:
    monkeypatch.setattr(raw, "_blob", lambda: None)
    a = raw.save(conn, "iex", "https://x/1", b"abc", "dam/1")
    raw.save(conn, "iex", "https://x/2", b"def", "dam/2")
    gone = raw.save(conn, "iex", "https://x/3", b"ghi", "dam/3")
    (raw.raw_root() / gone.path).unlink()
    with pytest.raises(RuntimeError, match="not set"):
        raw.push_all(conn)
    monkeypatch.setattr(raw, "_blob", lambda: store)
    assert raw.push_all(conn) == (2, 1)
    assert raw.push_all(conn) == (2, 1) and store.puts == 2
    assert store.blobs["raw/" + a.path] == b"abc"


def test_a_backup_is_copied_to_the_store(store: FakeBlob, tmp_path, monkeypatch) -> None:
    from iexf.store import backup

    dump = tmp_path / "iexf-20261213.dump"
    dump.write_bytes(b"PGDMP...")
    assert backup.to_blob(dump) == "backups/iexf-20261213.dump"
    assert store.blobs["backups/iexf-20261213.dump"] == b"PGDMP..."
    monkeypatch.setattr(raw, "_blob", lambda: None)
    assert backup.to_blob(dump) is None


def test_check_all_finds_missing_and_altered_files(conn, monkeypatch) -> None:
    monkeypatch.setattr(raw, "_blob", lambda: None)
    raw.save(conn, "iex", "https://x/1", b"abc", "dam/1")
    gone = raw.save(conn, "iex", "https://x/2", b"def", "dam/2")
    bent = raw.save(conn, "iex", "https://x/3", b"ghi", "dam/3")
    assert raw.check_all(conn) == (3, [], [])
    (raw.raw_root() / gone.path).unlink()
    (raw.raw_root() / bent.path).write_bytes(b"GHI")
    assert raw.check_all(conn) == (1, [gone.path], [bent.path])
