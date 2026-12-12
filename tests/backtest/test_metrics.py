from datetime import UTC, date, datetime

import polars as pl
import pytest

from iexf.backtest import metrics


def _frame(rows: list[tuple]) -> pl.DataFrame:
    return pl.DataFrame(
        rows,
        schema=[
            "delivery_date",
            "block",
            "lead_day",
            "q10",
            "q50",
            "q90",
            "naive",
            "cap",
            "actual",
        ],
        orient="row",
    ).with_columns(pl.lit(datetime(2024, 1, 1, tzinfo=UTC)).alias("issue_time"))


def test_block_groups_cover_the_day_once() -> None:
    groups = metrics.block_groups()
    assert len(groups) == 96
    assert groups[1] == "night" and groups[96] == "night"
    assert groups[30] == "morning" and groups[49] == "solar" and groups[77] == "evening_peak"


def test_hand_computed_metrics() -> None:
    d = date(2024, 1, 2)
    f = _frame(
        [
            (d, 1, 1, 900.0, 1000.0, 1100.0, 1200.0, 10000.0, 1100.0),  # err -100, naive err 100
            (d, 2, 1, 1800.0, 2000.0, 2500.0, 1500.0, 10000.0, 1700.0),  # err +300, naive 200
            (d, 77, 1, 8000.0, 9000.0, 9600.0, 10000.0, 10000.0, 10000.0),  # err -1000, at cap
            (d, 78, 1, 5000.0, 6000.0, 7000.0, None, 10000.0, 10000.0),  # err -4000, at cap
            (d, 79, 1, 5000.0, 6000.0, 7000.0, 1.0, 10000.0, None),  # no outcome: not scored
        ]
    )
    s = metrics.score(f).filter((pl.col("lead") == "all") & (pl.col("block_group") == "all"))
    row = s.row(0, named=True)
    assert row["n"] == 4
    assert row["mae"] == pytest.approx((100 + 300 + 1000 + 4000) / 4)
    assert row["rmse"] == pytest.approx(((100**2 + 300**2 + 1000**2 + 4000**2) / 4) ** 0.5)
    assert row["naive_mae"] == pytest.approx((100 + 200 + 0) / 3)
    assert row["rmae"] == pytest.approx(((100 + 300 + 1000) / 3) / 100)  # only rows with a naive
    assert row["smape"] == pytest.approx(
        (200 / 2100 + 600 / 3700 + 2000 / 19000 + 8000 / 16000) / 4
    )
    # pinball at 0.5 is half the absolute error
    assert row["pinball_50"] == pytest.approx(row["mae"] / 2)
    # q10: actual above in all four rows -> 0.1 * (200 + (-100 -> below: 0.9*100) ...)
    assert row["pinball_10"] == pytest.approx((0.1 * 200 + 0.9 * 100 + 0.1 * 2000 + 0.1 * 5000) / 4)
    assert row["pinball_90"] == pytest.approx((0.1 * 0 + 0.1 * 800 + 0.9 * 400 + 0.9 * 3000) / 4)
    assert row["coverage_10_90"] == pytest.approx(1 / 4)  # only the first row is inside
    assert row["n_at_cap"] == 2
    assert row["cap_hit_rate"] == pytest.approx(0.5)  # 9600 reaches 9500; 7000 does not
    peak = metrics.score(f).filter(
        (pl.col("lead") == "all") & (pl.col("block_group") == "evening_peak")
    )
    assert peak["n"][0] == 2 and peak["mae"][0] == pytest.approx(2500)


def test_level_and_shape_separates_the_two_errors() -> None:
    rows = []
    for day in range(1, 32):
        for block in (1, 49):
            actual = 2000.0 if block == 1 else 4000.0
            # forecast has the right shape (1:2) but a level 10% too high
            rows.append(
                (date(2024, 1, day), block, 20, 0.0, actual * 1.1, 0.0, actual, 1e4, actual)
            )
    out = metrics.level_and_shape(_frame(rows)).row(0, named=True)
    assert out["months"] == 1 and out["lead_month"] == 0
    assert out["level_mae"] == pytest.approx(300.0)
    assert out["level_mape"] == pytest.approx(0.1)
    assert out["shape_mae"] == pytest.approx(0.0, abs=1e-12)
    assert out["naive_level_mae"] == pytest.approx(0.0)
    partial = _frame(rows[:20])  # an incomplete month is not scored
    assert metrics.level_and_shape(partial).height == 0


def test_shape_error_is_measured_when_the_profile_is_wrong() -> None:
    rows = []
    for day in range(1, 32):
        # actual profile 2000 / 4000 (ratios 2/3, 4/3); forecast flat at the right level
        rows.append((date(2024, 1, day), 1, 20, 0.0, 3000.0, 0.0, 3000.0, 1e4, 2000.0))
        rows.append((date(2024, 1, day), 49, 20, 0.0, 3000.0, 0.0, 3000.0, 1e4, 4000.0))
    out = metrics.level_and_shape(_frame(rows)).row(0, named=True)
    assert out["level_mae"] == pytest.approx(0.0)
    assert out["shape_mae"] == pytest.approx(1 / 3)


def test_scores_by_lead_and_by_group() -> None:
    d = date(2024, 1, 2)
    f = _frame(
        [
            (d, 1, 1, 0.0, 1000.0, 2000.0, 1000.0, 1e4, 1100.0),
            (d, 77, 1, 0.0, 1000.0, 2000.0, 1000.0, 1e4, 1300.0),
            (d, 1, 2, 0.0, 1000.0, 2000.0, 1000.0, 1e4, 1500.0),
        ]
    )
    s = metrics.score(f)

    def mae(lead: str, group: str) -> float:
        return s.filter((pl.col("lead") == lead) & (pl.col("block_group") == group))["mae"][0]

    assert mae("1", "all") == pytest.approx(200) and mae("2", "all") == pytest.approx(500)
    assert mae("1", "evening_peak") == pytest.approx(300)
    assert mae("all", "night") == pytest.approx(300)
