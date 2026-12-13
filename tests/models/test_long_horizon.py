"""The trained long-horizon models on a market with a known seasonal structure."""

from datetime import date

import polars as pl
import pytest

from iexf.backtest import harness
from iexf.features import DataView, build
from iexf.forecast.issue import make_model
from iexf.models import ensemble
from iexf.models.common import FORWARD_CUTS, forward_blocks
from iexf.models.long_horizon import LgbmLong, RidgeLong, harmonics, input_columns, ratios, thin
from tests.models.test_seasonal_curve import T, make_view


@pytest.fixture(scope="module")
def view() -> DataView:
    return make_view()


@pytest.fixture(scope="module")
def results(view: DataView) -> dict[str, harness.BacktestResult]:
    models = [LgbmLong("DAM", "month_ahead"), RidgeLong("DAM", "month_ahead")]
    out = harness.run_many(
        models, view, "DAM", "month_ahead", date(2024, 3, 1), date(2024, 5, 1), train_days=300
    )
    return {r.model: r for r in out}


@pytest.mark.parametrize(("name", "limit"), [("lgbm_long", 0.08), ("ridge_long", 0.15)])
def test_model_recovers_a_seasonal_market(
    results: dict[str, harness.BacktestResult], name: str, limit: float
) -> None:
    f = results[name].forecasts.filter(pl.col("actual").is_not_null())
    assert f.height > 10_000
    assert ((f["q50"] - f["actual"]).abs() / f["actual"]).mean() < limit  # type: ignore[operator]
    assert (f["q10"] <= f["q50"]).all() and (f["q50"] <= f["q90"]).all()
    assert f["q90"].max() <= 10000 and f["q10"].min() >= 0  # type: ignore[operator]


@pytest.mark.parametrize("cls", [LgbmLong, RidgeLong])
def test_unfitted_model_gives_nulls(view: DataView, cls: type) -> None:
    model = cls("GDAM", "year_ahead")
    feats = harness.with_cap(build(view, T, "year_ahead", "GDAM"), view.caps, "GDAM")
    assert model.predict(feats)["q50"].null_count() == feats.height
    model.fit(pl.DataFrame())
    assert model.fitted_on == {} and model.predict(feats)["q50"].null_count() == feats.height


def test_inputs_do_not_depend_on_the_price_level(view: DataView) -> None:
    feats = build(view, T, "year_ahead", "DAM")
    priced = ["dam_mean365", "dam_level28", "dam_same_month_last_year", "dam_mean28_daytype"]
    doubled = feats.with_columns(pl.col(c) * 2 for c in priced)
    a, b = harmonics(ratios(feats, "DAM")), harmonics(ratios(doubled, "DAM"))
    columns = input_columns(a)
    assert {"x_anomaly", "x_norm", "x_lead_years", "h_doy_sin2"} <= set(columns)
    assert not any(c.startswith("dam_") for c in columns)
    for c in columns:
        assert (a[c] - b[c]).abs().max() < 1e-9, c  # type: ignore[operator]


def test_forecast_scales_with_the_price_level(view: DataView) -> None:
    issues = harness.issue_times("month_ahead", date(2024, 1, 1), date(2024, 4, 30))
    frames = [build(view, issue, "month_ahead", "DAM") for issue in issues]
    train = harness.training_frame(frames, view, "DAM", T)
    model = RidgeLong("DAM", "month_ahead")
    model.fit(train)
    assert model.fitted_on["issues"] == len(issues) == 8
    feats = build(view, T, "month_ahead", "DAM")
    priced = ["dam_mean365", "dam_level28", "dam_same_month_last_year", "dam_mean28_daytype"]
    base = model.predict(feats)
    twice = model.predict(feats.with_columns(pl.col(c) * 2 for c in priced))
    assert ((twice["q50"] / base["q50"]) - 2).abs().max() < 1e-9  # type: ignore[operator]


def test_thinning_is_even_and_repeatable() -> None:
    df = pl.DataFrame(
        {"issue_time": [1] * 1000, "delivery_date": list(range(1000)), "block": [1] * 1000}
    )
    a, b = thin(df, 300), thin(df.sample(fraction=1.0, shuffle=True, seed=3), 300)
    assert a.height <= 300 and a.equals(b)
    assert thin(df, 5000).height == 1000


def test_long_ensemble_members() -> None:
    assert ensemble.members_for("year_ahead") == (
        "long_ensemble",
        ("seasonal_curve", "lgbm_long"),
    )
    assert ensemble.members_for("day_ahead") == ("ensemble", ("lgbm", "lear"))
    model = make_model("long_ensemble", "DAM", "year_ahead")
    assert model.name == "long_ensemble"
    assert [m.name for m in model.members] == ["seasonal_curve", "lgbm_long"]  # type: ignore[attr-defined]
    assert make_model("lgbm_long", "GDAM", "month_ahead").name == "lgbm_long"
    assert make_model("ridge_long", "GDAM", "month_ahead").name == "ridge_long"


def test_lgbm_band_comes_from_replayed_forecasts(view: DataView) -> None:
    issues = harness.issue_times("month_ahead", date(2023, 2, 1), date(2024, 4, 30))
    frames = [build(view, issue, "month_ahead", "DAM") for issue in issues]
    train = harness.training_frame(frames, view, "DAM", T)
    # a market with noise the inputs cannot explain: the band must be about as wide as it
    noise = pl.Series("n", [((i * 2654435761) % 1000) / 1000 - 0.5 for i in range(train.height)])
    noisy = train.with_columns((pl.col("actual") * (1 + 0.4 * noise)).alias("actual"))
    model = LgbmLong("DAM", "month_ahead")
    model.fit(noisy)
    assert model.fitted_on["issues"] == len(issues)
    assert model.fitted_on["band_rows"] > 10_000
    pred = model.predict(noisy).with_columns(noisy["actual"])
    inside = ((pred["actual"] >= pred["q10"]) & (pred["actual"] <= pred["q90"])).mean()
    assert 0.7 < inside < 0.92  # type: ignore[operator]
    assert (pred["q10"] <= pred["q50"]).all() and (pred["q50"] <= pred["q90"]).all()


def test_forward_blocks_never_fit_on_a_day_they_score(view: DataView) -> None:
    issues = harness.issue_times("month_ahead", date(2023, 9, 1), date(2024, 4, 30))
    frames = [build(view, issue, "month_ahead", "DAM") for issue in issues]
    train = harness.training_frame(frames, view, "DAM", T)
    blocks = forward_blocks(train)
    assert 2 <= len(blocks) <= len(FORWARD_CUTS)
    scored = 0
    for fit, score in blocks:
        first_scored_issue = train.filter(score)["issue_time"].min()
        assert train.filter(fit)["issue_time"].max() < first_scored_issue  # type: ignore[operator]
        assert train.filter(fit)["delivery_date"].max() < first_scored_issue.date()  # type: ignore[union-attr,operator]
        assert train.filter(fit)["delivery_date"].max() < train.filter(score)["delivery_date"].min()  # type: ignore[operator]
        assert not (fit & score).any()
        scored += int(score.sum())
    # every scored row is scored once
    assert scored == sum(int(s.sum()) for _, s in blocks) <= train.height
    assert not any((a[1] & b[1]).any() for a in blocks for b in blocks if a is not b)
    assert forward_blocks(train.head(0)) == []
