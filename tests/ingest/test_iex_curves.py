from datetime import UTC, date, datetime
from decimal import Decimal

from iexf.ingest import iex_curves

FETCHED = datetime(2026, 12, 11, 19, 0, tzinfo=UTC)


def test_period_label_and_url() -> None:
    assert iex_curves.period_label(1) == "00:00-00:15"
    assert iex_curves.period_label(96) == "23:45-24:00"
    url = iex_curves.curve_url("GDAM", date(2026, 12, 10), 49)
    assert "green-day-ahead-market/aggregate-demand-supply" in url
    assert "date=10-12-2026" in url and "fromTime=12%3A00-12%3A15" in url


def test_parse_dam_curve(fixture_html) -> None:
    rows = iex_curves.parse_curve("DAM", fixture_html("dam_curve_2026-12-10_0000.html"), FETCHED)
    assert len(rows) == 20
    demand = sorted((r for r in rows if r.side == "demand"), key=lambda r: r.price_rs_mwh)
    supply = sorted((r for r in rows if r.side == "supply"), key=lambda r: r.price_rs_mwh)
    assert demand[0].price_low_rs_mwh == 0 and demand[0].price_rs_mwh == 1000
    assert demand[0].cumulative_mw == Decimal("14187.2")
    assert supply[-1].cumulative_mw == Decimal("13862.1")
    assert all(a.cumulative_mw >= b.cumulative_mw for a, b in zip(demand, demand[1:], strict=False))
    assert all(a.cumulative_mw <= b.cumulative_mw for a, b in zip(supply, supply[1:], strict=False))


def test_parse_curve_ignores_default_block_when_another_was_asked(fixture_html) -> None:
    html = fixture_html("gdam_curve_2026-12-10_1200.html")
    assert len(iex_curves.parse_curve("GDAM", html, FETCHED, (date(2026, 12, 10), 49))) == 20
    assert iex_curves.parse_curve("GDAM", html, FETCHED, (date(2026, 12, 10), 50)) == []
