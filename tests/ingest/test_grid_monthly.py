from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from iexf.ingest import grid_monthly
from iexf.ingest.payload import ParseError
from iexf.store import load, raw

TEXT = (
    Path(__file__).parent.parent / "fixtures/raw/grid-india/monthly_2026-10_supply_position.txt"
).read_text()


def test_parse_supply_position() -> None:
    rows = grid_monthly.parse_supply_position(TEXT)
    by = {r.state: r for r in rows}
    assert {r.month for r in rows} == {date(2026, 10, 1)}
    assert by["Uttar Pradesh"].region == "NR"
    assert by["Uttar Pradesh"].energy_met_mu == Decimal("13284")
    assert by["Uttar Pradesh"].peak_demand_mw == Decimal("26414")
    assert by["Uttar Pradesh"].peak_met_mw == Decimal("25886")
    assert by["Himachal Pradesh"].energy_req_mu == Decimal("1137")  # name on the next line
    assert by["Telangana"].region == "SR" and by["Telangana"].energy_met_mu == Decimal("9807")
    assert by["Kerala"].peak_met_mw == Decimal("5356")
    assert by["Assam"].region == "NER"
    assert sum(r.energy_met_mu for r in rows) == pytest.approx(Decimal("159873"), abs=20)
    assert "TOTAL" not in by and "ALL INDIA" not in by


def test_totals_are_checked() -> None:
    with pytest.raises(ParseError, match="states sum"):
        grid_monthly.parse_supply_position(
            TEXT.replace("13284            13284", "13284            3284")
        )
    with pytest.raises(ParseError):
        grid_monthly.parse_supply_position("POWER SUPPLY POSITION - OCTOBER 2026 nothing else")
    with pytest.raises(ParseError):
        grid_monthly.parse_supply_position("no month here")


def test_available_at_is_two_months_on() -> None:
    assert grid_monthly.assumed_available_at(date(2026, 10, 1)).isoformat() == (
        "2026-12-01T00:00:00+05:30"
    )
    assert grid_monthly.assumed_available_at(date(2026, 12, 1)).date() == date(2027, 2, 1)


def test_load_is_idempotent_and_guarded(conn) -> None:
    rows = grid_monthly.parse_supply_position(TEXT)
    stored = raw.save(conn, "grid-india", "file:x.pdf", b"%PDF", "monthly/x.pdf")
    at = grid_monthly.assumed_available_at(rows[0].month)
    assert load.load_state_month(conn, rows, at, stored.id) == len(rows)
    assert load.load_state_month(conn, rows, at, stored.id) == 0
    with pytest.raises(Exception, match="may only be written"):
        conn.execute("DELETE FROM state_month")
