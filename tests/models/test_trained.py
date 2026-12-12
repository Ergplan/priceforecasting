"""LightGBM, linear and ensemble models on a synthetic market with a known structure."""

from datetime import date, timedelta

import numpy as np
import polars as pl
import pytest

from iexf.models import lgbm
from iexf.models.ensemble import Ensemble
from iexf.models.lgbm import LgbmQuantile, LgbmSpread
from iexf.models.linear import Lear

CAP = 10000.0


def _data(days: int, seed: int, horizon: str = "day_ahead") -> pl.DataFrame:
    """Price = lag + a weather effect + noise, clipped at the cap in the evening."""
    rng = np.random.default_rng(seed)
    rows = []
    leads = [1] if horizon == "day_ahead" else [2, 5]
    for d in range(days):
        day = date(2024, 1, 1) + timedelta(days=d)
        for lead in leads:
            for block in range(1, 97):
                lag = 3000 + 20 * block + 300 * np.sin(d / 9) + rng.normal(0, 50)
                temp = 25 + 8 * np.sin(d / 5 + block / 15)
                price = lag + 60 * (temp - 25) + rng.normal(0, 150)
                if 69 <= block <= 88 and temp > 27:
                    price = CAP
                dam = price - 400 + rng.normal(0, 60)
                rows.append((day, block, lead, lag, temp, CAP, min(price, CAP), dam, price))
    return pl.DataFrame(
        rows,
        schema={
            "delivery_date": pl.Date(),
            "block": pl.Int32(),
            "lead_day": pl.Int32(),
            "dam_lag1": pl.Float64(),
            "temp_load_fc": pl.Float64(),
            "cap": pl.Float64(),
            "actual": pl.Float64(),
            "actual_dam": pl.Float64(),
            "actual_gdam": pl.Float64(),
        },
        orient="row",
    ).with_columns(pl.lit(None, pl.Float64).alias("never_seen"))


TRAIN, TEST = _data(60, 1), _data(8, 2).with_columns(pl.col("delivery_date").dt.offset_by("90d"))
FEATURES = TEST.drop("actual", "actual_dam", "actual_gdam")


def _mae(pred: pl.DataFrame, truth: str = "actual") -> float:
    j = pred.join(TEST, on=["delivery_date", "block"])
    return float((j["q50"] - j[truth]).abs().mean())  # type: ignore[arg-type]


@pytest.mark.parametrize("make", [LgbmQuantile, Lear, LgbmSpread])
def test_model_learns_orders_quantiles_and_is_deterministic(make) -> None:
    m = make("GDAM", "day_ahead")
    m.fit(TRAIN)
    p = m.predict(FEATURES)
    assert p.height == FEATURES.height and p["q50"].null_count() == 0
    assert (p["q10"] <= p["q50"]).all() and (p["q50"] <= p["q90"]).all()
    naive = float((TEST["dam_lag1"] - TEST["actual"]).abs().mean())  # type: ignore[arg-type]
    assert _mae(p) < 0.8 * naive
    again = make("GDAM", "day_ahead")
    again.fit(TRAIN)
    assert again.predict(FEATURES).equals(p)


def test_interval_covers_roughly_four_in_five() -> None:
    m = LgbmQuantile("DAM", "day_ahead")
    m.fit(TRAIN)
    j = m.predict(FEATURES).join(TEST, on=["delivery_date", "block"])
    cover = ((j["actual"] >= j["q10"]) & (j["actual"] <= j["q90"])).mean()
    assert 0.6 < cover < 0.95  # type: ignore[operator]


def test_cap_events_are_forecast_at_the_cap() -> None:
    m = LgbmQuantile("DAM", "day_ahead")
    m.fit(TRAIN)
    j = m.predict(FEATURES).join(TEST, on=["delivery_date", "block"])
    capped = j.filter(pl.col("actual") >= CAP - 0.5)
    assert capped.height > 20
    assert (capped["q90"] >= CAP - 0.5).mean() > 0.9  # type: ignore[operator]
    assert (j["q90"] <= CAP * 1.5).all()  # bounding to the cap itself is the harness's job


def test_cap_rule_moves_the_right_quantiles() -> None:
    q = np.array([[1.0, 2.0, 3.0]] * 4)
    out = lgbm._apply_cap(q, np.array([0.05, 0.2, 0.6, 0.95]), np.full(4, 9.0))
    assert out.tolist() == [[1, 2, 3], [1, 2, 9], [1, 9, 9], [9, 9, 9]]


def test_too_little_training_data_gives_nulls_not_numbers() -> None:
    for make in (LgbmQuantile, Lear, LgbmSpread):
        m = make("DAM", "day_ahead")
        m.fit(TRAIN.head(100))
        assert m.predict(FEATURES)["q50"].null_count() == FEATURES.height
        m.fit(pl.DataFrame())
        assert m.predict(FEATURES)["q50"].null_count() == FEATURES.height


def test_week_ahead_uses_a_model_per_lead_group() -> None:
    train, test = _data(40, 3, "week_ahead"), _data(3, 4, "week_ahead")
    m = LgbmQuantile("DAM", "week_ahead")
    m.fit(train)
    assert set(m._groups) == {(2, 3), (4, 8)}
    p = m.predict(test.drop("actual", "actual_dam", "actual_gdam"))
    assert p.height == test.height and p["q50"].null_count() == 0
    with pytest.raises(ValueError, match="no trained short-horizon model"):
        LgbmQuantile("DAM", "year_ahead").fit(train)


def test_importance_names_the_drivers() -> None:
    m = LgbmQuantile("DAM", "day_ahead")
    m.fit(TRAIN)
    imp = m.importance()
    assert imp["gain_share"].sum() == pytest.approx(1.0)
    assert set(imp["feature"][:3]) >= {"dam_lag1", "temp_load_fc"}
    assert "actual_dam" not in imp["feature"] and "cap" in imp["feature"].to_list()


def test_ensemble_is_the_mean_of_its_members() -> None:
    a, b = LgbmQuantile("DAM", "day_ahead"), Lear("DAM", "day_ahead")
    e = Ensemble([a, b])
    e.fit(TRAIN)
    p, pa, pb = e.predict(FEATURES), a.predict(FEATURES), b.predict(FEATURES)
    j = p.join(pa, on=["delivery_date", "block"], suffix="_a").join(
        pb, on=["delivery_date", "block"], suffix="_b"
    )
    for q in ("q10", "q50", "q90"):
        assert (j[q] - (j[f"{q}_a"] + j[f"{q}_b"]) / 2).abs().max() < 1e-6  # type: ignore[operator]


def test_calibrated_intervals_cover_about_four_in_five_and_keep_the_median() -> None:
    def stamped(df: pl.DataFrame) -> pl.DataFrame:
        return df.with_columns(
            (pl.col("delivery_date").cast(pl.Datetime("us", "UTC")) - pl.duration(days=1)).alias(
                "issue_time"
            )
        )

    train = stamped(_data(150, 3))
    test = _data(30, 4).with_columns(pl.col("delivery_date").dt.offset_by("200d"))
    features = test.drop("actual", "actual_dam", "actual_gdam")
    cover = {}
    preds = {}
    for flag in (False, True):
        m = LgbmQuantile("DAM", "day_ahead", calibrate=flag)
        m.fit(train)
        assert (m._groups[(1, 1)].widen is not None) is flag
        p = m.predict(features)
        assert (p["q10"] <= p["q50"]).all() and (p["q50"] <= p["q90"]).all()
        j = p.join(test, on=["delivery_date", "block"]).filter(pl.col("actual") < CAP)
        cover[flag] = ((j["actual"] >= j["q10"]) & (j["actual"] <= j["q90"])).mean()
        preds[flag] = p
    # the median model is the same; it differs only where the raw quantiles crossed
    assert float((preds[True]["q50"] - preds[False]["q50"]).abs().mean()) < 10  # type: ignore[arg-type]
    assert 0.72 < cover[True] < 0.9  # type: ignore[operator]
