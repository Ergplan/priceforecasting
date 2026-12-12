from datetime import UTC, date, datetime

import polars as pl
import pytest

from iexf import features
from iexf.backtest import harness, report
from iexf.features import DataView
from iexf.ingest.iex import IST
from iexf.models.baseline import SeasonalNaive
from tests.features.test_build import CAPS, POINTS, _curves, _prices, _weather, aggregate_weather


@pytest.fixture(scope="module")
def view() -> DataView:
    return DataView(_prices(), aggregate_weather(_weather(), POINTS), _curves(), CAPS)


def test_issue_schedule() -> None:
    daily = harness.issue_times("day_ahead", date(2024, 5, 30), date(2024, 6, 2))
    assert [t.day for t in daily] == [30, 31, 1, 2]
    assert all(t.hour == 9 and t.tzinfo is IST for t in daily)
    cycle = harness.issue_times("year_ahead", date(2024, 5, 1), date(2024, 6, 30))
    assert [(t.month, t.day) for t in cycle] == [(5, 1), (5, 16), (6, 1), (6, 16)]


def test_bound_clips_and_uncrosses() -> None:
    pred = pl.DataFrame(
        {
            "delivery_date": [date(2024, 6, 1)] * 2,
            "block": [1, 2],
            "q10": [-50.0, 9000.0],
            "q50": [100.0, 12000.0],
            "q90": [90.0, 15000.0],
        },
        schema_overrides={"block": pl.Int32},
    )
    out = harness.bound(pred, CAPS, "DAM").sort("block")
    assert out["q10"].to_list() == [0.0, 9000.0]
    assert out["q50"].to_list() == [100.0, 10000.0]
    assert out["q90"].to_list() == [100.0, 10000.0]
    early = pred.with_columns(pl.lit(date(2020, 1, 1)).alias("delivery_date"))
    with pytest.raises(ValueError, match="no market rule"):
        harness.bound(early, CAPS, "DAM")


def test_known_answer_weekly_series_has_zero_naive_error(view: DataView) -> None:
    # The synthetic price repeats every 7 days within a month, so the seasonal naive is exact
    # for targets whose previous week lies in the same month.
    result = harness.run(
        SeasonalNaive("DAM", "day_ahead"),
        view,
        "DAM",
        "day_ahead",
        date(2024, 5, 10),
        date(2024, 5, 25),
        train_days=40,
    )
    f = result.forecasts
    assert f["issue_time"].n_unique() == 16 and f.height == 16 * 96
    assert f["actual"].null_count() == 0
    assert (f["q50"] - f["actual"]).abs().max() == 0
    assert result.refits == 2  # the first issue and the 16th
    assert (f["q10"] <= f["q50"]).all() and (f["q50"] <= f["q90"]).all()


def test_training_frame_holds_only_outcomes_public_at_the_issue(view: DataView) -> None:
    seen = {}

    class Spy(SeasonalNaive):
        def fit(self, train: pl.DataFrame) -> None:
            seen["max_target"] = train["delivery_date"].max()
            seen["rows"] = train.height
            super().fit(train)

    harness.run(
        Spy("DAM", "week_ahead"),
        view,
        "DAM",
        "week_ahead",
        date(2024, 6, 16),
        date(2024, 6, 16),
        train_days=30,
    )
    # issued 09:00 on 16 June: DAM for 16 June is the newest public outcome
    assert seen["max_target"] == date(2024, 6, 16) and seen["rows"] > 0


def _leaky_features(view: DataView, issue: datetime, horizon: str, market: str) -> pl.DataFrame:
    """A feature pipeline that peeks: it copies the target's own price into a column."""
    honest = features.build(view, issue, horizon, market)
    answer = view.prices.filter(pl.col("market") == market).select(
        "delivery_date", "block", pl.col("price").alias("dam_naive_same_weekday_leak")
    )
    return (
        honest.join(answer, on=["delivery_date", "block"], how="left")
        .drop("dam_naive_same_weekday")
        .rename({"dam_naive_same_weekday_leak": "dam_naive_same_weekday"})
    )


def test_leaky_pipeline_is_caught_and_honest_one_passes(view: DataView) -> None:
    issues = harness.issue_times("day_ahead", date(2024, 6, 1), date(2024, 6, 3))

    def make() -> SeasonalNaive:
        return SeasonalNaive("DAM", "day_ahead")

    assert harness.audit_leakage(make, view, "DAM", "day_ahead", issues) == 3
    leaky = harness.run(
        make(),
        view,
        "DAM",
        "day_ahead",
        date(2024, 6, 1),
        date(2024, 6, 3),
        train_days=30,
        feature_fn=_leaky_features,
    )
    assert (leaky.forecasts["q50"] - leaky.forecasts["actual"]).abs().max() == 0  # too good
    with pytest.raises(harness.LeakageError):
        harness.audit_leakage(make, view, "DAM", "day_ahead", issues, feature_fn=_leaky_features)


def test_long_horizon_baseline_and_report(view: DataView, tmp_path) -> None:
    result = harness.run(
        SeasonalNaive("GDAM", "month_ahead"),
        view,
        "GDAM",
        "month_ahead",
        date(2024, 5, 1),
        date(2024, 7, 1),
        train_days=120,
    )
    f = result.forecasts
    assert f["issue_time"].n_unique() == 5
    assert f["q50"].null_count() == 0  # falls back to the 28-day mean where last year is missing
    assert f.filter(pl.col("delivery_date") > date(2024, 7, 15))["actual"].null_count() > 0
    run_id, md = report.write(result, tmp_path / "reports", tmp_path / "data")
    text = md.read_text()
    assert run_id in text and "Monthly level and daily shape" in text and "rmae" in text
    assert md.with_suffix(".html").exists()
    assert pl.read_parquet(next((tmp_path / "data").glob("*.parquet"))).height == f.height


def test_report_writes_metrics_to_the_database(view: DataView, conn, tmp_path) -> None:
    result = harness.run(
        SeasonalNaive("DAM", "day_ahead"),
        view,
        "DAM",
        "day_ahead",
        date(2024, 5, 10),
        date(2024, 5, 12),
        train_days=30,
    )
    run_id, _ = report.write(result, tmp_path / "r", tmp_path / "d", conn)
    report.write(result, tmp_path / "r", tmp_path / "d", conn)  # same run again: replaced
    assert conn.execute("SELECT count(*) FROM backtest_run").fetchone() == (1,)
    mae = conn.execute(
        "SELECT value, n FROM backtest_metric WHERE run_id=%s AND lead='all' "
        "AND block_group='all' AND metric='mae'",
        (run_id,),
    ).fetchone()
    assert mae == (0.0, 288)


def test_corruption_touches_every_table_after_the_instant_only(view: DataView) -> None:
    instant = datetime(2024, 6, 1, 9, 0, tzinfo=IST)
    bad = harness.corrupt_after(view, instant)
    for name, col in (
        ("prices", "price"),
        ("weather", "value"),
        ("curves", "cumulative_mw"),
        ("curves", "price_hi"),
    ):
        before, after = getattr(view, name), getattr(bad, name)
        if before.is_empty():
            continue
        later = before["available_at"] > instant.astimezone(UTC)
        changed = before[col] != after[col]
        assert (changed == later).all(), (name, col)


def test_a_window_without_a_scheduled_issue_is_an_error(view: DataView) -> None:
    with pytest.raises(ValueError, match="no month_ahead issue"):
        harness.run(
            SeasonalNaive("DAM", "month_ahead"),
            view,
            "DAM",
            "month_ahead",
            date(2024, 6, 2),
            date(2024, 6, 15),
        )
