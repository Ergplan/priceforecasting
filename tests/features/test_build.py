"""Invariant 1: features at issue time T depend only on data available at T."""

from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import polars as pl
import pytest

from iexf.features import DataView, build, save_snapshot, snapshot_id
from iexf.features.view import aggregate_weather
from iexf.ingest import weather
from iexf.ingest.iex import IST, assumed_available_at

ROOT = Path(__file__).parent.parent.parent
POINTS = ROOT / "config/weather_points.yaml"
HORIZONS = ("day_ahead", "week_ahead", "month_ahead", "year_ahead")
T = datetime(2024, 6, 15, 9, 0, tzinfo=IST)  # issue time: 09:00 IST
START, END = date(2023, 4, 1), date(2024, 7, 15)  # data runs a month past T
TS = pl.Datetime("us", "UTC")


def _prices() -> pl.DataFrame:
    rows = []
    day = START
    while day <= END:
        for market, base in (("DAM", 4000.0), ("GDAM", 4500.0), ("RTM", 3800.0)):
            for block in range(1, 97):
                price = base + 10 * block + (day.toordinal() % 7) * 50 + day.month * 20
                rows.append(
                    (
                        market,
                        day,
                        block,
                        min(price, 10000.0),
                        6000.0 + block,
                        9000.0,
                        7000.0,
                        assumed_available_at(market, day, block),
                    )
                )
        day += timedelta(days=1)
    return pl.DataFrame(
        rows,
        schema={
            "market": pl.String(),
            "delivery_date": pl.Date(),
            "block": pl.Int32(),
            "price": pl.Float64(),
            "unconstrained_mw": pl.Float64(),
            "purchase_bid_mw": pl.Float64(),
            "sell_bid_mw": pl.Float64(),
            "available_at": TS,
        },
        orient="row",
    )


def _weather() -> pl.DataFrame:
    points, leads = weather.load_points(POINTS)
    rows = []
    t = datetime(2023, 4, 1, tzinfo=UTC)
    stop = datetime(2024, 7, 15, tzinfo=UTC)
    while t < stop:
        for p in points:
            for v in p.variables:
                for lead in (0, *leads):
                    value = 20 + (t.hour - 12) * 0.5 + t.month + lead * 0.1 + p.lat * 0.01
                    rows.append((p.name, v, t, lead, value, weather.available_at(t, lead)))
        t += timedelta(hours=3)
    return pl.DataFrame(
        rows,
        schema={
            "point": pl.String(),
            "variable": pl.String(),
            "valid_time": TS,
            "lead_days": pl.Int32(),
            "value": pl.Float64(),
            "available_at": TS,
        },
        orient="row",
    )


def _curves() -> pl.DataFrame:
    rows = []
    for day in (date(2024, 6, 14), date(2024, 6, 15), date(2024, 6, 16), date(2024, 6, 20)):
        for block in range(1, 97):
            for i in range(1, 11):
                avail = assumed_available_at("DAM", day, block)
                rows.append(("DAM", day, block, "supply", i * 1000.0, 1000.0 * i + day.day, avail))
                rows.append(("DAM", day, block, "demand", i * 1000.0, 12000.0 - 900 * i, avail))
    return pl.DataFrame(
        rows,
        schema={
            "market": pl.String(),
            "delivery_date": pl.Date(),
            "block": pl.Int32(),
            "side": pl.String(),
            "price_hi": pl.Float64(),
            "cumulative_mw": pl.Float64(),
            "available_at": TS,
        },
        orient="row",
    )


CAPS = pl.DataFrame(
    [(m, date(2023, 4, 4), date(9999, 12, 31), 10000.0, 0.0) for m in ("DAM", "GDAM", "RTM")],
    schema={
        "market": pl.String(),
        "valid_from": pl.Date(),
        "valid_to": pl.Date(),
        "cap": pl.Float64(),
        "floor": pl.Float64(),
    },
    orient="row",
)


@pytest.fixture(scope="module")
def raw_weather() -> pl.DataFrame:
    return _weather()


@pytest.fixture(scope="module")
def view(raw_weather: pl.DataFrame) -> DataView:
    return DataView(_prices(), aggregate_weather(raw_weather, POINTS), _curves(), CAPS)


def _corrupt_future(view: DataView, raw_weather: pl.DataFrame, at: datetime = T) -> DataView:
    """Change every row that was not available at `at`, and add rows that did not exist."""
    future = pl.col("available_at") > at.astimezone(UTC)
    prices = view.prices.with_columns(
        pl.when(future).then(pl.col("price") * 3 + 777).otherwise(pl.col("price")).alias("price"),
        pl.when(future)
        .then(pl.lit(5.0))
        .otherwise(pl.col("purchase_bid_mw"))
        .alias("purchase_bid_mw"),
        pl.when(future).then(pl.lit(0.0)).otherwise(pl.col("sell_bid_mw")).alias("sell_bid_mw"),
        pl.when(future)
        .then(pl.lit(1.0))
        .otherwise(pl.col("unconstrained_mw"))
        .alias("unconstrained_mw"),
    )
    extra = (
        prices.filter(future)
        .head(500)
        .with_columns((pl.col("delivery_date") + pl.duration(days=400)).alias("delivery_date"))
    )
    raw_w = raw_weather.with_columns(
        pl.when(future).then(pl.col("value") + 50).otherwise(pl.col("value")).alias("value")
    )
    curves = view.curves.with_columns(
        pl.when(future)
        .then(pl.col("cumulative_mw") * 9)
        .otherwise(pl.col("cumulative_mw"))
        .alias("cumulative_mw")
    )
    return DataView(pl.concat([prices, extra]), aggregate_weather(raw_w, POINTS), curves, CAPS)


@pytest.mark.parametrize("horizon", HORIZONS)
@pytest.mark.parametrize("market", ["DAM", "GDAM"])
def test_no_look_ahead(
    view: DataView, raw_weather: pl.DataFrame, horizon: str, market: str
) -> None:
    clean = build(view, T, horizon, market)
    dirty = build(_corrupt_future(view, raw_weather), T, horizon, market)
    assert clean.equals(dirty)
    assert snapshot_id(clean) == snapshot_id(dirty)


@pytest.mark.parametrize(
    "at",
    [
        datetime(2024, 6, 15, 0, 0, tzinfo=IST),  # midnight IST: date boundary differs from UTC
        datetime(2024, 6, 14, 18, 30, tzinfo=UTC),  # the same instant given in UTC
        datetime(2024, 6, 15, 5, 29, 59, tzinfo=IST),  # just before a UTC day boundary
        datetime(2024, 6, 14, 15, 59, 59, tzinfo=IST),  # one second before DAM results
        datetime(2024, 3, 1, 9, 0, tzinfo=IST),
        datetime(2024, 1, 1, 9, 0, tzinfo=IST),
        datetime(2023, 12, 31, 15, 45, tzinfo=IST),
        datetime(2024, 5, 5, 12, 0, 0, tzinfo=IST),  # exactly a weather run's availability
    ],
)
def test_no_look_ahead_at_awkward_issue_times(
    view: DataView, raw_weather: pl.DataFrame, at: datetime
) -> None:
    dirty = _corrupt_future(view, raw_weather, at)
    for horizon in ("day_ahead", "week_ahead", "year_ahead"):
        assert build(view, at, horizon, "DAM").equals(build(dirty, at, horizon, "DAM"))


def test_row_available_exactly_at_issue_time_is_used(view: DataView) -> None:
    exact = datetime(2024, 6, 14, 16, 0, tzinfo=IST)  # DAM for 15 June becomes available
    before = build(view, exact - timedelta(seconds=1), "week_ahead", "DAM")
    at = build(view, exact, "week_ahead", "DAM")
    assert before["dam_age_days"].min() == 2 and at["dam_age_days"].min() == 1


def test_refuses_to_forecast_blocks_already_published(view: DataView) -> None:
    afternoon = datetime(2024, 6, 15, 17, 0, tzinfo=IST)  # results for the 16th are out
    with pytest.raises(ValueError, match="already published"):
        build(view, afternoon, "day_ahead", "DAM")


def test_weather_aggregate_needs_every_point(raw_weather: pl.DataFrame) -> None:
    hour = raw_weather["valid_time"][0]
    partial = raw_weather.filter(~((pl.col("point") == "delhi") & (pl.col("valid_time") == hour)))
    agg = aggregate_weather(partial, POINTS)
    assert (
        agg.filter((pl.col("series") == "temp_load") & (pl.col("valid_time") == hour)).height == 0
    )
    assert agg.filter((pl.col("series") == "rad_solar") & (pl.col("valid_time") == hour)).height > 0


def test_unknown_feature_group_is_an_error(view: DataView, monkeypatch: pytest.MonkeyPatch) -> None:
    import sys

    build_module = sys.modules["iexf.features.build"]
    monkeypatch.setattr(
        build_module, "horizon_spec", lambda _: {"first_day": 1, "last_day": 1, "groups": ["typo"]}
    )
    with pytest.raises(ValueError, match="unknown feature groups"):
        build(view, T, "day_ahead", "DAM")


def test_corruption_fixture_really_changes_data(view: DataView, raw_weather: pl.DataFrame) -> None:
    dirty = _corrupt_future(view, raw_weather)
    assert not dirty.prices.equals(view.prices)
    assert not dirty.weather.equals(view.weather)
    later = T + timedelta(days=10)  # once the changed rows are available, features must move
    assert not build(view, later, "day_ahead", "DAM").equals(
        build(dirty, later, "day_ahead", "DAM")
    )


@pytest.mark.parametrize(
    ("horizon", "days"),
    [("day_ahead", 1), ("week_ahead", 7), ("month_ahead", 30), ("year_ahead", 365)],
)
def test_one_row_per_target_block(view: DataView, horizon: str, days: int) -> None:
    f = build(view, T, horizon, "DAM")
    assert f.height == days * 96
    assert f.select("delivery_date", "block").is_unique().all()
    assert f["delivery_date"].min() == T.date() + timedelta(
        days=2 if horizon == "week_ahead" else 1
    )


def test_day_ahead_uses_the_latest_day_actually_available(view: DataView) -> None:
    f = build(view, T, "day_ahead", "DAM")
    # At 09:00 IST on 15 June, DAM for 15 June is known (cleared on the 14th); the 16th is not.
    assert f["dam_age_days"].unique().to_list() == [1]
    block1 = f.filter(pl.col("block") == 1)
    known = view.prices.filter(
        (pl.col("market") == "DAM")
        & (pl.col("delivery_date") == date(2024, 6, 15))
        & (pl.col("block") == 1)
    )["price"][0]
    assert block1["dam_lag1"][0] == known
    # RTM: the latest block available at 09:00 is the one starting at 09:00 (block 37)
    assert f["rtm_mean_last96"][0] is not None
    # curve: the 15 June curve is the latest available one; the 16th is not yet public
    assert block1["supply_total"][0] == 10000.0 + 15


def test_weather_forecast_takes_the_shortest_lead_available(view: DataView) -> None:
    f = build(view, T, "week_ahead", "DAM")
    leads = (
        f.filter(pl.col("temp_load_fc_lead").is_not_null())
        .group_by("lead_day")
        .agg(
            pl.col("temp_load_fc_lead").min().alias("lo"),
            pl.col("temp_load_fc_lead").max().alias("hi"),
        )
    )
    for lead_day, lo, hi in leads.iter_rows():
        assert lead_day <= lo <= hi <= lead_day + 2, (
            lead_day,
            lo,
            hi,
        )  # never a run issued after T
    assert f.filter(pl.col("lead_day") == 8)["temp_load_fc"].null_count() > 0  # beyond 7 days
    # climatology covers every target hour the (3-hourly) synthetic data has
    sampled = f.filter(pl.col("valid_time").dt.hour() % 3 == 0)
    assert sampled.height > 0 and sampled["temp_load_norm"].null_count() == 0


def test_horizons_only_get_their_declared_groups(view: DataView) -> None:
    month = build(view, T, "month_ahead", "DAM")
    assert "dam_lag1" not in month.columns and "temp_load_fc" not in month.columns
    assert "dam_mean28_daytype" in month.columns and "dam_same_month_last_year" in month.columns
    year = build(view, T, "year_ahead", "GDAM")
    assert (
        year.filter(pl.col("delivery_date") == date(2024, 7, 10))[
            "gdam_same_month_last_year"
        ].null_count()
        == 0
    )
    # June 2025 targets need June 2024, which is not complete at T: honestly null
    assert (
        year.filter(pl.col("delivery_date") == date(2025, 6, 10))[
            "gdam_same_month_last_year"
        ].null_count()
        == 96
    )


def test_holiday_flag(view: DataView) -> None:
    f = build(view, datetime(2024, 8, 14, 9, 0, tzinfo=IST), "day_ahead", "DAM")
    assert f["is_holiday"].unique().to_list() == [1]  # 15 August


def test_snapshot_is_reproducible(view: DataView, tmp_path: Path) -> None:
    a = build(view, T, "day_ahead", "DAM")
    b = build(view, T, "day_ahead", "DAM")
    assert snapshot_id(a) == snapshot_id(b)
    path = save_snapshot(a, "day_ahead", "DAM", tmp_path)
    assert snapshot_id(a) in path.name
    assert pl.read_parquet(path).equals(a)


def test_rejects_naive_time_and_non_target_market(view: DataView) -> None:
    with pytest.raises(ValueError):
        build(view, datetime(2024, 6, 15, 9, 0), "day_ahead", "DAM")
    with pytest.raises(ValueError):
        build(view, T, "day_ahead", "RTM")


def test_rtm_day_with_missing_blocks_does_not_duplicate_targets() -> None:
    prices = _prices().filter(
        ~(
            (pl.col("market") == "RTM")
            & (pl.col("delivery_date") == T.date() - timedelta(days=1))
            & pl.col("block").is_in([36, 37])
        )
    )
    view = DataView(prices, aggregate_weather(_weather(), POINTS), _curves(), CAPS)
    out = build(view, T, "day_ahead", "DAM")
    assert out.height == 96 and out["block"].n_unique() == 96


def test_naive_same_weekday_is_the_latest_available_day_with_the_target_weekday() -> None:
    view = DataView(_prices(), aggregate_weather(_weather(), POINTS), _curves(), CAPS)
    out = build(view, T, "week_ahead", "DAM")
    prices = _prices().filter(pl.col("market") == "DAM")
    # issued 09:00 on Sat 15 June: DAM for 15 June is the latest available day
    for target, source in ((date(2024, 6, 17), date(2024, 6, 10)), (date(2024, 6, 22), T.date())):
        got = out.filter(pl.col("delivery_date") == target).sort("block")
        want = prices.filter(pl.col("delivery_date") == source).sort("block")
        assert got["dam_naive_same_weekday"].to_list() == want["price"].to_list()


def test_yoy_ratio_needs_two_full_years_and_matches_the_means() -> None:
    base = _prices()
    short = DataView(base, aggregate_weather(_weather(), POINTS), _curves(), CAPS)
    assert build(short, T, "year_ahead", "DAM")["dam_yoy_ratio"].null_count() == 365 * 96
    older = base.filter(pl.col("delivery_date") < date(2024, 4, 1)).with_columns(
        pl.col("delivery_date").dt.offset_by("-1y"),
        pl.col("available_at").dt.offset_by("-1y"),
        pl.col("price") * 0.8,
    )
    prices = pl.concat([older, base]).unique(["market", "delivery_date", "block"], keep="last")
    view = DataView(prices, aggregate_weather(_weather(), POINTS), _curves(), CAPS)
    dam = prices.filter((pl.col("market") == "DAM") & (pl.col("delivery_date") <= T.date()))
    year = dam.filter(pl.col("delivery_date") > T.date() - timedelta(days=365))
    prev = dam.filter(
        (pl.col("delivery_date") > T.date() - timedelta(days=730))
        & (pl.col("delivery_date") <= T.date() - timedelta(days=365))
    )
    want = float(year["price"].sum()) / float(prev["price"].sum()) * prev.height / year.height
    got = build(view, T, "year_ahead", "DAM")["dam_yoy_ratio"].unique().to_list()
    assert got == [pytest.approx(want)] and 1.0 < want < 1.3


def test_extra_holidays_from_config_are_added(tmp_path, monkeypatch):
    import sys

    b = sys.modules["iexf.features.build"]
    (tmp_path / "config").mkdir()
    (tmp_path / "config/holidays.yaml").write_text("extra: [2024-03-12]\n")
    monkeypatch.setattr(b, "ROOT", tmp_path)
    b._extra_holidays.cache_clear()
    b._holidays.cache_clear()
    try:
        assert date(2024, 3, 12) in b._holidays(2024)
        assert date(2024, 8, 15) in b._holidays(2024)  # the national list is kept
        assert date(2024, 3, 12) not in b._holidays(2025)
    finally:
        b._extra_holidays.cache_clear()
        b._holidays.cache_clear()
