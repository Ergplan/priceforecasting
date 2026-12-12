from datetime import UTC, date, datetime

import psycopg
import pytest

from iexf.ingest import iex, iex_curves
from iexf.monitor import quality
from iexf.store import db, load, raw
from tests.conftest import TEST_DB

FETCHED = datetime(2026, 12, 11, 19, 0, tzinfo=UTC)


def _load_fixture(conn, fixture_html, market, name):
    html = fixture_html(name)
    stored = raw.save(conn, "iex", f"https://example/{name}", html.encode(), f"{market}/x/{name}")
    return load.load_prices(conn, iex.parse_snapshot(market, html, FETCHED), stored.id)


def test_reload_is_idempotent(conn, fixture_html) -> None:
    name = "dam_snapshot_range_2022-04-01_02.html"
    assert _load_fixture(conn, fixture_html, "DAM", name) == 192
    assert _load_fixture(conn, fixture_html, "DAM", name) == 0
    assert conn.execute("SELECT count(*) FROM price_actual").fetchone() == (192,)
    assert conn.execute("SELECT count(*) FROM raw_file").fetchone() == (1,)
    assert conn.execute("SELECT sum(row_count) FROM audit_log").fetchone() == (192,)


def test_revision_takes_fetch_time_and_keeps_old_value_in_audit(conn, fixture_html) -> None:
    name = "rtm_snapshot_2026-12-11.html"
    html = fixture_html(name)
    _load_fixture(conn, fixture_html, "RTM", name)
    revised = html.replace('\\"mcp\\":\\"3760.65\\"', '\\"mcp\\":\\"3800.00\\"')
    assert revised != html
    later = datetime(2026, 12, 13, 0, 0, tzinfo=UTC)
    stored = raw.save(conn, "iex", "https://example/rev", revised.encode(), "RTM/x/rev", later)
    # parsed exactly as production would: the parser alone would give the assumed time
    assert load.load_prices(conn, iex.parse_snapshot("RTM", revised, later), stored.id) == 1
    got = conn.execute(
        "SELECT price_rs_mwh, available_at, available_at_basis FROM price_actual "
        "WHERE market='RTM' AND block=1"
    ).fetchone()
    assert got == (3800, later, "observed")
    detail = conn.execute("SELECT detail FROM audit_log WHERE action='revision'").fetchone()
    assert detail is not None and detail[0]["old_price"] == "3760.65"
    untouched = conn.execute(
        "SELECT available_at_basis FROM price_actual WHERE market='RTM' AND block=2"
    ).fetchone()
    assert untouched == ("assumed",)


def test_guard_holds_on_a_production_connection_after_a_load(fixture_html, conn) -> None:
    """The writer flag must not outlive the load transaction (review finding)."""
    with db.connect(TEST_DB) as prod:
        name = "rtm_snapshot_2026-12-11.html"
        html = fixture_html(name)
        with prod.transaction():
            stored = raw.save(prod, "iex", "https://example/p", html.encode(), "RTM/x/p")
        load.load_prices(prod, iex.parse_snapshot("RTM", html, FETCHED), stored.id)
        with pytest.raises(psycopg.errors.RaiseException):
            prod.execute("UPDATE price_actual SET price_rs_mwh = 1")
        with pytest.raises(psycopg.errors.RaiseException):
            prod.execute(
                "INSERT INTO clearing_curve VALUES ('DAM','2026-01-01',1,'demand',0,1000,1,"
                "'data',now(),'assumed',%s)",
                (stored.id,),
            )
    # and the load was committed even though nothing committed explicitly
    assert conn.execute("SELECT count(*) FROM price_actual").fetchone() == (96,)


def test_curve_budget_stops_and_resumes_without_refetching_settled_blocks(
    conn, fixture_html
) -> None:
    calls: list[str] = []

    def fake_fetch(url: str) -> bytes:
        calls.append(url)
        return fixture_html("dam_curve_2026-12-10_0000.html").encode()

    quiet = lambda _: None  # noqa: E731
    day = date(2026, 12, 10)
    used, _ = iex_curves.ingest_curves(conn, "DAM", day, day, 5, fake_fetch, None, quiet)
    assert used == 5 and len(calls) == 5
    # fetched "now", which is before settlement for this fixture date in the test clock?
    settled = iex.fetched_after_settlement(datetime.now(UTC), day)
    used, _ = iex_curves.ingest_curves(conn, "DAM", day, day, 4, fake_fetch, None, quiet)
    assert used == 4
    blocks = sorted({int(u.split("fromTime=")[1][:2]) * 4 + 1 for u in calls[5:]})
    assert (blocks[0] > 1) == settled  # settled pages are skipped; unsettled are fetched again


def test_stale_page_is_fetched_again() -> None:
    before = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)
    assert not iex.fetched_after_settlement(before, date(2026, 12, 11))
    assert not iex.fetched_after_settlement(before, date(2026, 12, 10))
    assert iex.fetched_after_settlement(before, date(2026, 12, 9))


def test_direct_writes_are_rejected(conn, fixture_html) -> None:
    _load_fixture(conn, fixture_html, "RTM", "rtm_snapshot_2026-12-11.html")
    for sql in (
        "INSERT INTO price_actual SELECT * FROM price_actual",
        "UPDATE price_actual SET price_rs_mwh = 1",
        "DELETE FROM price_actual",
        "TRUNCATE price_actual",
        "DELETE FROM clearing_curve",
        "UPDATE raw_file SET sha256 = 'x'",
        "DELETE FROM raw_file",
    ):
        with pytest.raises(psycopg.errors.RaiseException):
            conn.execute(sql)
    assert conn.execute("SELECT count(*) FROM price_actual").fetchone() == (96,)


def test_missing_blocks_are_reported_as_a_gap(conn, fixture_html) -> None:
    html = fixture_html("dam_snapshot_range_2022-04-01_02.html")
    rows = iex.parse_snapshot("DAM", html, FETCHED)
    kept = [r for r in rows if not (r.delivery_date == date(2022, 4, 2) and r.block > 90)]
    stored = raw.save(conn, "iex", "https://example/gap", html.encode(), "DAM/x/gap")
    load.load_prices(conn, kept, stored.id)
    rep = quality.check_prices(conn, "DAM")
    assert rep.partial_days == {date(2022, 4, 2): 90}
    assert rep.days_complete == 1 and not rep.ok
    assert conn.execute("SELECT count(*) FROM price_actual").fetchone() == (186,)


def test_out_of_bounds_price_is_reported(conn, fixture_html) -> None:
    html = fixture_html("rtm_snapshot_2026-12-11.html")
    bad = html.replace('\\"mcp\\":\\"3760.65\\"', '\\"mcp\\":\\"20000.01\\"')
    stored = raw.save(conn, "iex", "https://example/oob", bad.encode(), "RTM/x/oob")
    load.load_prices(conn, iex.parse_snapshot("RTM", bad, FETCHED), stored.id)
    rep = quality.check_prices(conn, "RTM")
    assert rep.out_of_bounds == [(date(2026, 12, 11), 1, 20000.01)]


def test_rebuild_from_raw_reproduces_tables(conn, fixture_html) -> None:
    def fake_fetch(url: str) -> bytes:
        if "aggregate-demand-supply" in url:
            return fixture_html("dam_curve_2026-12-10_0000.html").encode()
        return fixture_html("dam_snapshot_range_2022-04-01_02.html").encode()

    quiet = lambda _: None  # noqa: E731
    today = date(2026, 12, 12)
    iex.ingest_prices(conn, "DAM", date(2022, 4, 1), date(2022, 4, 2), fake_fetch, today, quiet)
    used, _ = iex_curves.ingest_curves(
        conn, "DAM", date(2026, 12, 10), date(2026, 12, 10), 3, fake_fetch, today, quiet
    )
    assert used == 3

    def snapshot():
        cols = "market, delivery_date, block, price_rs_mwh, available_at, raw_file_id"
        p = conn.execute(f"SELECT {cols} FROM price_actual ORDER BY 1, 2, 3").fetchall()
        c = conn.execute("SELECT * FROM clearing_curve ORDER BY 1, 2, 3, 4, 6").fetchall()
        return p, c

    before = snapshot()
    assert len(before[0]) == 192 and len(before[1]) == 20
    calls = []
    iex.ingest_prices(
        conn,
        "DAM",
        date(2022, 4, 1),
        date(2022, 4, 2),
        lambda u: calls.append(u) or b"",
        today,
        quiet,
    )
    assert calls == []  # settled range already stored: no second request
    load.clear_parsed(conn)
    assert conn.execute("SELECT count(*) FROM price_actual").fetchone() == (0,)
    iex.rebuild_prices(conn)
    iex_curves.rebuild_curves(conn)
    assert snapshot() == before


def test_curve_crossing_matches_published_price(conn, fixture_html) -> None:
    html = fixture_html("dam_curve_2026-12-10_0000.html")
    stored = raw.save(conn, "iex", "https://example/c", html.encode(), "DAM/curve/c")
    load.load_curves(conn, iex_curves.parse_curve("DAM", html, FETCHED), stored.id)
    assert quality.check_curves(conn, "DAM").no_price == 1
    # block 1 of 2026-12-10: demand and supply cross in the 4001-5000 step
    snap = fixture_html("rtm_snapshot_2026-12-11.html")
    as_dam = snap.replace("11-12-2026", "10-12-2026").replace(
        '\\"mcp\\":\\"3760.65\\"', '\\"mcp\\":\\"PRICE\\"'
    )
    for price, exact, within, flagged in (("4367.74", 1, 1, 0), ("5000.01", 0, 1, 0)):
        s2 = raw.save(conn, "iex", f"https://example/{price}", b"x" + price.encode(), "DAM/x/p")
        rows = iex.parse_snapshot("DAM", as_dam.replace("PRICE", price), FETCHED)
        load.load_prices(conn, [r for r in rows if r.block == 1], s2.id)
        c = quality.check_curves(conn, "DAM")
        assert (c.exact_bucket, c.within_one_bucket, len(c.flagged)) == (exact, within, flagged)
    s3 = raw.save(conn, "iex", "https://example/far", b"far", "DAM/x/far")
    rows = iex.parse_snapshot("DAM", as_dam.replace("PRICE", "9000.00"), FETCHED)
    load.load_prices(conn, [r for r in rows if r.block == 1], s3.id)
    assert len(quality.check_curves(conn, "DAM").flagged) == 1
