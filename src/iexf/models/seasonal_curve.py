"""Seasonal price curve for month-ahead and year-ahead.

P50 for a block = level of the target day x the seasonal 96-block shape.

    level = trailing-year mean x month index of the target
            x (1 + (anomaly - 1) * exp(-lead / tau))        # today's departure from the
            x yoy ** (damp * lead / 365)                    # seasonal norm fades with lead

`anomaly` is the last 28 days' level over what the trailing-year mean and the current
month's index would give. The shape is the last year's profile for the target's season
and day type, blended with the last 28 days' profile with a weight exp(-lead / tau_shape).
The three parameters, `tau`, `damp` and `tau_shape`, are chosen on past issues by a
small grid search; everything else is a feature built from history
available at the issue. P10 and P90 are the P50 times quantiles of actual / P50 on
past issues, by lead month and time-of-day group.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import polars as pl

from iexf.backtest.metrics import with_block_group
from iexf.models.common import empty_prediction

TAUS = (10.0, 30.0, 90.0, 1e9)
SHAPE_TAUS = (1e-9, 30.0, 90.0, 1e9)  # 1e-9: seasonal shape only; 1e9: recent shape only
DAMPS = (0.0, 0.5, 1.0)
MIN_SAMPLES = 2000


def curve(market: str, tau: float, damp: float, tau_shape: float) -> pl.Expr:
    m = market.lower()
    norm = pl.col(f"{m}_mean365") * pl.col(f"{m}_index_now")
    anomaly = pl.col(f"{m}_level28") / norm
    lead = pl.col("lead_day").cast(pl.Float64)
    level = (
        pl.col(f"{m}_mean365")
        * pl.col(f"{m}_month_index")
        * (1 + (anomaly - 1) * (-lead / tau).exp())
        * pl.col(f"{m}_yoy_ratio").fill_null(1.0).pow(damp * lead / 365)
    )
    w = (-lead / tau_shape).exp()
    shape = pl.col(f"{m}_shape") * (1 - w) + pl.col("_recent_shape") * w
    return level * shape


def with_recent_shape(df: pl.DataFrame, market: str) -> pl.DataFrame:
    """The last 28 days' profile for each target's day type, as a ratio to its day mean
    (the seasonal shape where there is none)."""
    m = market.lower()
    recent = pl.col(f"{m}_mean28_daytype") / pl.col(f"{m}_mean28_daytype").mean().over(
        "issue_time", "delivery_date"
    )
    return df.with_columns(recent.fill_null(pl.col(f"{m}_shape")).alias("_recent_shape"))


@dataclass
class SeasonalCurve:
    market: str
    horizon: str
    name: str = "seasonal_curve"
    tau: float = 30.0
    damp: float = 0.5
    tau_shape: float = 30.0
    fitted_on: dict = field(default_factory=dict)
    _ratio: pl.DataFrame | None = field(default=None, repr=False)
    _global: tuple[float, float] = (1.0, 1.0)

    def _lead_month(self) -> pl.Expr:
        return (pl.col("lead_day") // 30).alias("lead_month")

    def fit(self, train: pl.DataFrame) -> None:
        self._ratio, self._global, self.fitted_on = None, (1.0, 1.0), {}
        if train.is_empty():
            return
        train = train.filter(pl.col("actual").is_not_null())
        train = with_recent_shape(train, self.market)
        best = None
        sample = train.filter(pl.col("block") % 8 == 0)  # a twelfth of the rows is enough
        for tau in TAUS:
            for damp in DAMPS:
                for tau_shape in SHAPE_TAUS:
                    err = sample.select(
                        (curve(self.market, tau, damp, tau_shape) - pl.col("actual")).abs().mean()
                    ).item()
                    if err is not None and (best is None or err < best[0]):
                        best = (err, tau, damp, tau_shape)
        if best is None:
            return
        _, self.tau, self.damp, self.tau_shape = best
        scored = (
            with_block_group(train)
            .with_columns(
                curve(self.market, self.tau, self.damp, self.tau_shape).alias("_p"),
                self._lead_month(),
            )
            .filter(pl.col("_p").is_not_null() & (pl.col("_p") > 0))
            .with_columns((pl.col("actual") / pl.col("_p")).alias("_r"))
        )
        if scored.is_empty():
            return
        self.fitted_on = {
            "rows": scored.height,
            "issues": scored["issue_time"].n_unique(),
            "target_months": scored.select(
                pl.col("delivery_date").dt.truncate("1mo").n_unique()
            ).item(),
            "tau_days": self.tau,
            "damp": self.damp,
            "tau_shape_days": self.tau_shape,
        }
        self._global = (
            float(scored["_r"].quantile(0.1) or 1.0),
            float(scored["_r"].quantile(0.9) or 1.0),
        )
        self._ratio = (
            scored.group_by("lead_month", "block_group")
            .agg(
                pl.col("_r").quantile(0.1).alias("r10"),
                pl.col("_r").quantile(0.9).alias("r90"),
                pl.len().alias("_n"),
            )
            .filter(pl.col("_n") >= MIN_SAMPLES)
            .drop("_n")
        )

    def predict(self, features: pl.DataFrame) -> pl.DataFrame:
        if not self.fitted_on:
            return empty_prediction(features)
        df = with_block_group(with_recent_shape(features, self.market)).with_columns(
            curve(self.market, self.tau, self.damp, self.tau_shape).alias("q50"), self._lead_month()
        )
        if self._ratio is not None and self._ratio.height:
            df = df.join(self._ratio, on=["lead_month", "block_group"], how="left")
        else:
            null = pl.lit(None, pl.Float64)
            df = df.with_columns(null.alias("r10"), null.alias("r90"))
        return df.select(
            "delivery_date",
            "block",
            (pl.col("q50") * pl.col("r10").fill_null(self._global[0])).alias("q10"),
            "q50",
            (pl.col("q50") * pl.col("r90").fill_null(self._global[1])).alias("q90"),
        )
