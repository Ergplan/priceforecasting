from datetime import date, timedelta
from pathlib import Path

import polars as pl
import pytest

from iexf.forecast import scenario
from tests.models.test_reclear import DEMAND, PRICE, SUPPLY

CONFIG = Path(__file__).resolve().parents[2] / "config/scenarios.yaml"


def _curves_and_prices(days: int = 4) -> tuple[pl.DataFrame, pl.DataFrame]:
    curves, prices = [], []
    for d in range(days):
        day = date(2026, 12, 8) + timedelta(days=d)  # Tue to Fri in winter
        for block in range(1, 97):
            for p, dem, sup in zip(PRICE, DEMAND, SUPPLY, strict=True):
                curves.append(("DAM", day, block, "demand", p, dem + 10 * block))
                curves.append(("DAM", day, block, "supply", p, sup))
            prices.append(("DAM", day, block, 4500.0, 6000.0))
    return (
        pl.DataFrame(
            curves,
            schema=["market", "delivery_date", "block", "side", "price_hi", "cumulative_mw"],
            orient="row",
        ),
        pl.DataFrame(
            prices,
            schema=["market", "delivery_date", "block", "price", "unconstrained_mw"],
            orient="row",
        ),
    )


def test_scenarios_reproduce_from_config() -> None:
    scenarios, min_blocks = scenario.load(CONFIG)
    assert [s.name for s in scenarios][0] == "base" and min_blocks > 0
    assert {"high_supply", "low_supply"} <= {s.name for s in scenarios}
    curves, prices = _curves_and_prices()
    a = scenario.effects(curves, prices, "DAM", scenarios, min_blocks)
    b = scenario.effects(curves, prices, "DAM", scenario.load(CONFIG)[0], min_blocks)
    assert a.equals(b) and a.height == len(scenarios) * 4  # one season, one day type, 4 bands


def test_scenario_effects_have_the_right_sign_and_base_is_one() -> None:
    scenarios, min_blocks = scenario.load(CONFIG)
    e = scenario.effects(*_curves_and_prices(), "DAM", scenarios, min_blocks)

    def ratio(name: str) -> pl.Series:
        return e.filter(pl.col("scenario") == name)["ratio"]

    assert (ratio("base") == 1.0).all()
    assert (ratio("high_supply") < 1).all() and (ratio("low_supply") > 1).all()
    assert (ratio("high_demand") > 1).all() and (ratio("low_demand") < 1).all()
    assert set(e["season"]) == {"winter"} and set(e["day_type"]) == {"weekday"}
    # too few blocks in a regime: the scenario is absent there, not guessed
    assert scenario.effects(*_curves_and_prices(1), "DAM", scenarios, 1000).is_empty()


def _forecast() -> pl.DataFrame:
    rows = []
    for day in (date(2027, 1, 5), date(2027, 1, 6), date(2027, 6, 8)):
        for block in range(1, 97):
            rows.append((day, block, 3000.0, 4000.0, 5000.0))
    return pl.DataFrame(rows, schema=["delivery_date", "block", "q10", "q50", "q90"], orient="row")


def test_apply_and_monthly_summary() -> None:
    scenarios, min_blocks = scenario.load(CONFIG)
    e = scenario.effects(*_curves_and_prices(), "DAM", scenarios, min_blocks)
    out = scenario.apply(_forecast(), e)
    base = out.filter(pl.col("scenario") == "base")
    assert base.height == 3 * 96 and (base["q50"] == 4000.0).all()
    low = out.filter(pl.col("scenario") == "low_supply")
    assert low.height == 2 * 96  # the June day is monsoon: no curves there, so no scenario
    assert (low["q50"] > 4000).all() and (low["q10"] <= low["q50"]).all()
    s = scenario.monthly_summary(out)
    jan = s.filter((pl.col("scenario") == "base") & (pl.col("month") == date(2027, 1, 1))).row(
        0, named=True
    )
    assert jan["days"] == 2 and jan["rtc_q50"] == 4000 and jan["peak_q90"] == 5000
    jan_low = s.filter(
        (pl.col("scenario") == "low_supply") & (pl.col("month") == date(2027, 1, 1))
    ).row(0, named=True)
    assert jan_low["rtc_q50"] > 4000 and jan_low["solar_q50"] > 4000
    assert s.filter(pl.col("scenario") == "low_supply").height == 1


def _states(months: int) -> pl.DataFrame:
    rows = []
    for i in range(months):
        month = date(2024 + i // 12, i % 12 + 1, 1)
        rows.append(("Gujarat", "WR", month, 12000.0 + 100 * i, 11990.0 + 100 * i))
        rows.append(("Punjab", "NR", month, 6000.0 + 40 * i, 5980.0 + 40 * i))
    return pl.DataFrame(
        rows, schema=["state", "region", "month", "energy_req_mu", "energy_met_mu"], orient="row"
    )


def test_state_balances_sum_to_the_national_figure() -> None:
    b = scenario.state_balance(_states(2))
    for month in b["month"].unique():
        part = b.filter(pl.col("month") == month)
        total = part.filter(pl.col("state") == "ALL INDIA").row(0, named=True)
        states = part.filter(pl.col("state") != "ALL INDIA")
        assert total["energy_req_mu"] == states["energy_req_mu"].sum()
        assert total["shortfall_mu"] == pytest.approx(states["shortfall_mu"].sum()) == 30.0


def test_balance_to_price_refuses_too_few_months_and_fits_enough() -> None:
    def price(n: int) -> pl.DataFrame:
        s = _states(n)
        return s.group_by("month").agg((pl.col("energy_req_mu").sum() * 0.25).alias("price"))

    with pytest.raises(scenario.InsufficientData, match="1 available"):
        scenario.fit_balance_price(_states(1), price(1))
    fit = scenario.fit_balance_price(_states(30), price(30))
    assert fit["months"] == 30 and fit["r2_in_sample"] > 0.99
    assert fit["coef_per_sd"]["energy_req_mu"] > 0
