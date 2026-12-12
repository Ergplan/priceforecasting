from datetime import date

import numpy as np
import polars as pl
import pytest

from iexf.models import reclear

PRICE = np.arange(1000.0, 11000.0, 1000.0)  # bucket tops 1,000 .. 10,000
DEMAND = np.array([9000, 8500, 8000, 7000, 6000, 5500, 5000, 4500, 4200, 4000.0])
SUPPLY = np.array([2000, 3000, 4500, 6000, 7000, 7500, 8000, 8200, 8300, 8400.0])


def test_zero_shift_clears_inside_the_crossing_bucket() -> None:
    # supply first reaches demand in the 5,000 bucket (7000 >= 6000); below it 6000 < 7000
    price = reclear.clear(PRICE, DEMAND, SUPPLY)
    assert 4000 < price <= 5000
    assert price == pytest.approx(4000 + 1000 * 1000 / 2000)


def test_more_demand_raises_the_price_and_more_supply_lowers_it() -> None:
    base = reclear.clear(PRICE, DEMAND, SUPPLY)
    assert reclear.clear(PRICE, DEMAND, SUPPLY, demand_shift_mw=1500) > base
    assert reclear.clear(PRICE, DEMAND, SUPPLY, supply_shift_mw=1500) < base
    prices = [reclear.clear(PRICE, DEMAND, SUPPLY, demand_shift_mw=s) for s in range(0, 6000, 500)]
    assert prices == sorted(prices)


def test_unmet_demand_clears_at_the_top_and_glut_at_the_bottom() -> None:
    assert reclear.clear(PRICE, DEMAND, SUPPLY, demand_shift_mw=50_000) == 10000.0
    assert reclear.clear(PRICE, DEMAND, SUPPLY, supply_shift_mw=50_000) == 1000.0
    assert reclear.clear(PRICE, DEMAND, SUPPLY, demand_shift_mw=-50_000) == 1000.0


def test_bad_curves_are_rejected() -> None:
    with pytest.raises(ValueError, match="equal length"):
        reclear.clear(PRICE, DEMAND[:-1], SUPPLY)
    with pytest.raises(ValueError, match="ascending"):
        reclear.clear(PRICE[::-1], DEMAND, SUPPLY)


def test_clear_blocks_from_a_curve_frame() -> None:
    rows = []
    for block in (1, 2):
        for p, d, s in zip(PRICE, DEMAND, SUPPLY, strict=True):
            rows.append(("DAM", date(2026, 12, 10), block, "demand", p, d + 1000 * (block - 1)))
            rows.append(("DAM", date(2026, 12, 10), block, "supply", p, s))
    curves = pl.DataFrame(
        rows,
        schema=["market", "delivery_date", "block", "side", "price_hi", "cumulative_mw"],
        orient="row",
    )
    out = reclear.clear_blocks(curves).sort("block")
    assert out["price"][0] == pytest.approx(4500) and out["price"][1] > out["price"][0]
    shifted = reclear.clear_blocks(curves, demand_shift_mw=1000).sort("block")
    assert shifted["price"][0] == pytest.approx(out["price"][1])
