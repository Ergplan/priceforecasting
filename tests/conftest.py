import os
from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest

from iexf.store import db, load

FIXTURES = Path(__file__).parent / "fixtures" / "raw" / "iex"
ROOT = Path(__file__).parent.parent
TEST_DB = os.environ.get("TEST_DATABASE_URL", "postgresql://iexf:iexf@localhost/iexf_test")


@pytest.fixture
def fixture_html():
    def read(name: str) -> str:
        return (FIXTURES / name).read_text()

    return read


@pytest.fixture
def conn(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[psycopg.Connection]:
    monkeypatch.setenv("IEXF_RAW_DIR", str(tmp_path / "raw"))
    monkeypatch.delenv("BLOB_READ_WRITE_TOKEN", raising=False)  # never the real store
    with psycopg.connect(TEST_DB, autocommit=True) as c:
        c.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public")
        db.migrate(c)
        load.seed_market_rule(c, ROOT / "config/market_rule.yaml")
        yield c
