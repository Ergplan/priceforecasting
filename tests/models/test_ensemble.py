"""The quantile-averaged ensemble, in backtest and in production."""

from datetime import UTC, date, datetime

import polars as pl
import pytest

from iexf.backtest.harness import BacktestResult
from iexf.models import ensemble

ISSUE = datetime(2024, 1, 1, tzinfo=UTC)


def _result(model: str, q50: list[float], market: str = "DAM", horizon: str = "day_ahead"):
    n = len(q50)
    f = pl.DataFrame(
        {
            "issue_time": [ISSUE] * n,
            "delivery_date": [date(2024, 1, 2)] * n,
            "block": list(range(1, n + 1)),
            "q10": [v - 100 for v in q50],
            "q50": q50,
            "q90": [v + 100 for v in q50],
            "actual": [3000.0] * n,
        }
    )
    return BacktestResult(model, market, horizon, f, refits=1, skipped=2, train_days=60)


def test_combine_averages_quantiles_on_rows_every_member_forecast() -> None:
    a = _result("lgbm", [1000.0, 2000.0, 3000.0])
    b = _result("lear", [3000.0, 4000.0])  # no forecast for block 3
    out = ensemble.combine([a, b])
    assert out.model == "ensemble" and (out.refits, out.skipped, out.train_days) == (1, 2, 60)
    f = out.forecasts.sort("block")
    assert f["block"].to_list() == [1, 2]
    assert f["q50"].to_list() == [2000.0, 3000.0]
    assert f["q10"].to_list() == [1900.0, 2900.0] and f["q90"].to_list() == [2100.0, 3100.0]
    assert f["actual"].to_list() == [3000.0, 3000.0]


def test_combine_refuses_members_of_different_markets_or_horizons() -> None:
    with pytest.raises(ValueError, match="same market and horizon"):
        ensemble.combine([_result("a", [1.0]), _result("b", [1.0], market="GDAM")])
    with pytest.raises(ValueError, match="same market and horizon"):
        ensemble.combine([_result("a", [1.0]), _result("b", [1.0], horizon="week_ahead")])


class _Fixed:
    def __init__(self, q50: float | None, market: str = "DAM", horizon: str = "day_ahead"):
        self.q50, self.market, self.horizon, self.name, self.fits = q50, market, horizon, "f", 0

    def fit(self, train: pl.DataFrame) -> None:
        self.fits += 1

    def predict(self, features: pl.DataFrame) -> pl.DataFrame:
        v = pl.lit(self.q50, pl.Float64)
        return features.select(
            "delivery_date", "block", (v - 10).alias("q10"), v.alias("q50"), (v + 10).alias("q90")
        )


def test_ensemble_model_forecasts_only_where_every_member_does() -> None:
    # as `combine` does in the backtest: a block a member cannot forecast is left empty
    # (the issue then takes it from the baseline and flags it), never averaged over fewer
    feats = pl.DataFrame({"delivery_date": [date(2024, 1, 2)] * 2, "block": [1, 2]})
    model = ensemble.Ensemble([_Fixed(100.0), _Fixed(300.0)])  # type: ignore[arg-type]
    assert (model.market, model.horizon, model.name) == ("DAM", "day_ahead", "ensemble")
    assert model.predict(feats)["q50"].to_list() == [200.0, 200.0]
    members = [_Fixed(100.0), _Fixed(300.0), _Fixed(None)]
    model = ensemble.Ensemble(members, name="long_ensemble")  # type: ignore[arg-type]
    model.fit(pl.DataFrame())
    assert [m.fits for m in members] == [1, 1, 1]
    out = model.predict(feats)
    assert out.height == 2 and out["q50"].null_count() == 2
