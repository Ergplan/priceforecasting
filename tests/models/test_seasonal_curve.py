"""Seasonal backbone features and the seasonal curve on a market with a known structure."""

from datetime import date, datetime, timedelta

import polars as pl
import pytest

from iexf.backtest import harness, metrics
from iexf.features import DataView, build
from iexf.features.build import seasons
from iexf.ingest.iex import IST, assumed_available_at
from iexf.models.seasonal_curve import SeasonalCurve
from tests.features.test_build import CAPS, POINTS, _curves, _weather, aggregate_weather

INDEX = {
    1: 0.9,
    2: 0.9,
    3: 1.0,
    4: 1.2,
    5: 1.3,
    6: 1.1,
    7: 0.9,
    8: 0.8,
    9: 0.9,
    10: 1.1,
    11: 1.0,
    12: 0.9,
}
LEVEL = 4000.0


def _shape(season: str, weekend: bool, block: int) -> float:
    peak = 1.5 if 69 <= block <= 88 else (0.6 if 37 <= block <= 68 else 0.9875)
    tilt = {"winter": 0.0, "summer": 0.1, "monsoon": -0.1, "post_monsoon": 0.05}[season]
    tilt *= 0.5 if weekend else 1.0
    return peak + (tilt if 69 <= block <= 88 else -tilt * 20 / 76)


def _price(day: date, block: int) -> float:
    return LEVEL * INDEX[day.month] * _shape(seasons()[day.month], day.weekday() >= 5, block)


def make_view() -> DataView:
    rows = []
    day = date(2022, 1, 1)
    while day <= date(2024, 9, 30):
        for market in ("DAM", "GDAM"):
            for block in range(1, 97):
                rows.append(
                    (
                        market,
                        day,
                        block,
                        _price(day, block),
                        6000.0,
                        9000.0,
                        7000.0,
                        assumed_available_at(market, day, block),
                    )
                )
        day += timedelta(days=1)
    prices = pl.DataFrame(
        rows,
        schema={
            "market": pl.String(),
            "delivery_date": pl.Date(),
            "block": pl.Int32(),
            "price": pl.Float64(),
            "unconstrained_mw": pl.Float64(),
            "purchase_bid_mw": pl.Float64(),
            "sell_bid_mw": pl.Float64(),
            "available_at": pl.Datetime("us", "UTC"),
        },
        orient="row",
    )
    caps = CAPS.with_columns(pl.lit(date(2020, 1, 1)).alias("valid_from"))
    return DataView(prices, aggregate_weather(_weather(), POINTS), _curves(), caps)


@pytest.fixture(scope="module")
def view() -> DataView:
    return make_view()


T = datetime(2024, 6, 1, 9, 0, tzinfo=IST)


def test_profile_features_recover_the_structure(view: DataView) -> None:
    f = build(view, T, "year_ahead", "DAM")
    by_day = f.group_by("delivery_date").agg(pl.col("dam_shape").mean())
    assert ((by_day["dam_shape"] - 1).abs() < 1e-9).all()  # the curve integrates to its level
    for day, block in ((date(2024, 7, 10), 77), (date(2024, 12, 14), 50), (date(2025, 4, 2), 5)):
        row = f.filter((pl.col("delivery_date") == day) & (pl.col("block") == block)).row(
            0, named=True
        )
        day_mean = sum(_price(day, b) for b in range(1, 97)) / 96
        assert row["dam_shape"] == pytest.approx(_price(day, block) / day_mean, rel=1e-6)
        # the index is relative to the trailing-year mean, which is the level here
        year_mean = (
            sum(
                INDEX[m] * d
                for m, d in zip(
                    range(1, 13), (31, 28.5, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31), strict=True
                )
            )
            / 365.5
        )
        assert row["dam_month_index"] == pytest.approx(INDEX[day.month] / year_mean, rel=0.01)
    assert f["dam_index_now"].n_unique() == 1 and f["dam_level28"].null_count() == 0


def test_profile_features_are_null_without_a_year_of_history(view: DataView) -> None:
    early = build(view, datetime(2022, 9, 1, 9, 0, tzinfo=IST), "month_ahead", "DAM")
    assert early["dam_month_index"].null_count() == early.height
    assert early["dam_shape"].null_count() < early.height  # the shape needs no full year


def test_seasonal_curve_is_exact_on_a_purely_seasonal_market(view: DataView) -> None:
    result = harness.run(
        SeasonalCurve("DAM", "year_ahead"),
        view,
        "DAM",
        "year_ahead",
        date(2024, 1, 1),
        date(2024, 3, 1),
        train_days=200,
    )
    f = result.forecasts.filter(pl.col("actual").is_not_null())
    assert f.height > 100_000
    assert ((f["q50"] - f["actual"]).abs() / f["actual"]).max() < 0.02  # type: ignore[operator]
    assert (f["q10"] <= f["q50"]).all() and (f["q50"] <= f["q90"]).all()
    assert f["q90"].max() <= 10000  # type: ignore[operator]
    ls = metrics.level_and_shape(f)
    assert (ls["shape_mae"] < 0.005).all() and (ls["level_mape"] < 0.02).all()


def test_fit_reports_what_it_rests_on_and_unfitted_gives_nulls(view: DataView) -> None:
    m = SeasonalCurve("GDAM", "month_ahead")
    feats = harness.with_cap(build(view, T, "month_ahead", "GDAM"), view.caps, "GDAM")
    assert m.predict(feats)["q50"].null_count() == feats.height
    frames = [
        harness.with_cap(build(view, t, "month_ahead", "GDAM"), view.caps, "GDAM")
        for t in harness.issue_times("month_ahead", date(2024, 1, 1), date(2024, 5, 16))
    ]
    m.fit(harness.training_frame(frames, view, "GDAM", T))
    assert m.fitted_on["issues"] == 10 and m.fitted_on["target_months"] >= 5
    assert m.fitted_on["rows"] > 20_000 and m.fitted_on["tau_days"] in (10.0, 30.0, 90.0, 1e9)
    assert m.predict(feats)["q50"].null_count() == 0
