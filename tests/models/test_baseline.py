from datetime import date

import polars as pl

from iexf.models.baseline import SeasonalNaive, naive_point


def _rows(n: int, resid: float) -> pl.DataFrame:
    return pl.DataFrame(
        {
            "delivery_date": [date(2024, 1, 1)] * n,
            "block": [(i % 96) + 1 for i in range(n)],
            "lead_day": [1] * n,
            "dam_naive_same_weekday": [3000.0] * n,
            "actual": [3000.0 + resid * ((i % 11) - 5) for i in range(n)],
        },
        schema_overrides={"block": pl.Int32, "lead_day": pl.Int32},
    )


def test_quantiles_come_from_past_errors() -> None:
    m = SeasonalNaive("DAM", "day_ahead")
    m.fit(_rows(96 * 30, 100.0))
    p = m.predict(_rows(96, 0.0).drop("actual"))
    assert p.height == 96 and p["q50"].unique().to_list() == [3000.0]
    assert (p["q10"] < p["q50"]).all() and (p["q90"] > p["q50"]).all()
    assert (p["q10"] >= 3000 - 500).all() and (p["q90"] <= 3000 + 500).all()


def test_unfitted_or_empty_training_gives_a_point_only() -> None:
    m = SeasonalNaive("DAM", "day_ahead")
    m.fit(pl.DataFrame())
    p = m.predict(_rows(96, 0.0).drop("actual"))
    assert (p["q10"] == p["q50"]).all() and (p["q90"] == p["q50"]).all()


def test_long_horizon_reference_scales_last_year_and_falls_back() -> None:
    df = pl.DataFrame(
        {
            "gdam_same_month_last_year": [4000.0, None, 4000.0],
            "gdam_yoy_ratio": [1.1, 1.1, None],
            "gdam_mean28_daytype": [3000.0, 3000.0, 3000.0],
        }
    )
    out = df.select(naive_point("GDAM", "year_ahead").alias("p"))["p"].to_list()
    assert out == [4400.0, 3000.0, 4000.0]
