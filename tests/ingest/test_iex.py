from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

import httpx
import pytest

from iexf.ingest import iex
from iexf.ingest.payload import ParseError

FETCHED = datetime(2026, 12, 11, 19, 0, tzinfo=UTC)


def test_block_of() -> None:
    assert iex.block_of("00:00 - 00:15") == 1
    assert iex.block_of("23:45-24:00") == 96
    assert iex.block_of("Total (MWh)") is None
    with pytest.raises(ParseError):
        iex.block_of("00:00 - 01:00")


def test_parse_dam_range_two_days(fixture_html) -> None:
    rows = iex.parse_snapshot("DAM", fixture_html("dam_snapshot_range_2022-04-01_02.html"), FETCHED)
    assert len(rows) == 192
    assert {r.delivery_date for r in rows} == {date(2022, 4, 1), date(2022, 4, 2)}
    first = min(rows, key=lambda r: (r.delivery_date, r.block))
    assert first.price_rs_mwh == Decimal("20000.00")
    assert first.purchase_bid_mw == Decimal("17593.10")
    assert first.cleared_mw == Decimal("7417.10")
    assert first.congestion is False
    assert first.available_at_basis == "assumed"
    assert first.available_at.isoformat() == "2022-03-31T16:00:00+05:30"


def test_parse_gdam_has_components(fixture_html) -> None:
    rows = iex.parse_snapshot("GDAM", fixture_html("gdam_snapshot_2026-12-11.html"), FETCHED)
    assert len(rows) == 96
    first = min(rows, key=lambda r: r.block)
    assert first.price_rs_mwh == Decimal("10000")
    assert first.components is not None
    assert first.components["wind_cleared_volume"] == 100.3
    assert first.sell_bid_mw == Decimal("450")


def test_parse_rtm_period_without_spaces(fixture_html) -> None:
    rows = iex.parse_snapshot("RTM", fixture_html("rtm_snapshot_2026-12-11.html"), FETCHED)
    assert sorted(r.block for r in rows) == list(range(1, 97))
    first = min(rows, key=lambda r: r.block)
    assert first.available_at.isoformat() == "2026-12-11T00:00:00+05:30"


def test_live_fetch_before_assumed_time_is_observed(fixture_html) -> None:
    early = datetime(2026, 12, 11, 8, 0, tzinfo=UTC)  # 13:30 IST on the day before delivery
    rows = iex.parse_snapshot("DAM", fixture_html("dam_snapshot_today_2026-12-12.html"), early)
    assert rows and all(r.available_at_basis == "observed" for r in rows)
    assert all(r.available_at == early for r in rows)


def test_malformed_pages_raise(fixture_html) -> None:
    with pytest.raises(ParseError):
        iex.parse_snapshot("DAM", "<html><body>Service unavailable</body></html>", FETCHED)
    good = fixture_html("rtm_snapshot_2026-12-11.html")
    broken = good.replace('\\"mcp\\":\\"3760.65\\"', '\\"mcp\\":\\"n/a\\"')
    assert broken != good
    with pytest.raises(ParseError):
        iex.parse_snapshot("RTM", broken, FETCHED)


def test_ranges_cover_without_overlap() -> None:
    r = iex.ranges(date(2022, 4, 1), date(2022, 6, 5))
    assert r[0] == (date(2022, 4, 1), date(2022, 5, 1))
    assert r[-1][1] == date(2022, 6, 5)
    assert all((b[0] - a[1]).days == 1 for a, b in zip(r, r[1:], strict=False))


def test_page_without_records_section_raises(fixture_html) -> None:
    curve_page = fixture_html("dam_curve_2026-12-10_0000.html")
    with pytest.raises(ParseError):
        iex.parse_snapshot("DAM", curve_page, FETCHED)


def test_fetcher_stops_at_once_when_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    def fake_get(url: str, **_: object) -> httpx.Response:
        calls.append(url)
        return httpx.Response(403)

    monkeypatch.setattr(httpx, "get", fake_get)
    with pytest.raises(RuntimeError, match="refused"):
        iex.Fetcher(pause_s=0).get("https://example/x")
    assert len(calls) == 1


def test_stage0_fixtures_hold_real_data() -> None:
    fixtures = Path(__file__).parent.parent / "fixtures" / "raw" / "iex"
    dam = (fixtures / "dam_snapshot_range_2022-04-01_02.html").read_text().replace('\\"', '"')
    assert '"date":"01-04-2022","period":"00:00 - 00:15"' in dam
    curve = (fixtures / "dam_curve_2026-12-10_0000.html").read_text().replace('\\"', '"')
    assert curve.count('"buyDemand"') == 10
