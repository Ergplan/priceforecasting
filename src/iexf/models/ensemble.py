"""Quantile-averaged ensemble of other models."""

from __future__ import annotations

from dataclasses import dataclass, field

import polars as pl

from iexf.backtest.harness import BacktestResult, Model

KEY = ["issue_time", "delivery_date", "block"]
Q = ["q10", "q50", "q90"]
MEMBERS = ("lgbm", "lear")  # the models averaged by the default ensemble
# ridge_long is left out: in the first backtest (66 issues to 2026-12-01) it lost to the
# baseline by 28% at year-ahead and pulled the three-model average below it. The choice
# was made on that window, so the ensemble's figures on it are mildly flattering.
LONG_MEMBERS = ("seasonal_curve", "lgbm_long")
LONG_NAME = "long_ensemble"


def members_for(horizon: str) -> tuple[str, tuple[str, ...]]:
    """Name and member families of the ensemble for a horizon."""
    if horizon in ("month_ahead", "year_ahead"):
        return LONG_NAME, LONG_MEMBERS
    return "ensemble", MEMBERS


def average(frames: list[pl.DataFrame], on: list[str]) -> pl.DataFrame:
    """Mean of each quantile across frames, for rows that every frame forecast."""
    out = frames[0]
    for i, other in enumerate(frames[1:], start=1):
        out = out.join(
            other.select(*on, *[pl.col(q).alias(f"{q}_{i}") for q in Q]), on=on, how="inner"
        )
    n = len(frames)
    return out.with_columns(
        (pl.sum_horizontal(q, *[f"{q}_{i}" for i in range(1, n)]) / n).alias(q) for q in Q
    ).drop([f"{q}_{i}" for q in Q for i in range(1, n)])


def combine(results: list[BacktestResult], name: str = "ensemble") -> BacktestResult:
    """The backtest of the ensemble, from its members' backtests of the same issues."""
    first = results[0]
    if any((r.market, r.horizon) != (first.market, first.horizon) for r in results):
        raise ValueError("ensemble members must be backtests of the same market and horizon")
    forecasts = average([r.forecasts for r in results], KEY)
    return BacktestResult(
        name,
        first.market,
        first.horizon,
        forecasts,
        first.refits,
        first.skipped,
        first.train_days,
    )


@dataclass
class Ensemble:
    members: list[Model]
    name: str = "ensemble"
    market: str = field(init=False)
    horizon: str = field(init=False)

    def __post_init__(self) -> None:
        self.market = self.members[0].market  # type: ignore[attr-defined]
        self.horizon = self.members[0].horizon  # type: ignore[attr-defined]

    def fit(self, train: pl.DataFrame) -> None:
        for m in self.members:
            m.fit(train)

    def predict(self, features: pl.DataFrame) -> pl.DataFrame:
        """Average of the members on the blocks every member forecast; other blocks are
        null, as in `combine`, so production matches what was backtested."""
        preds = [m.predict(features) for m in self.members]
        usable = [p.filter(pl.col("q50").is_not_null()) for p in preds]
        return features.select("delivery_date", "block").join(
            average(usable, ["delivery_date", "block"]), on=["delivery_date", "block"], how="left"
        )
