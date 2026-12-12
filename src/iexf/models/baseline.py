"""Baselines. They always run (invariant 6) and every other model is judged against them."""

from __future__ import annotations

from dataclasses import dataclass, field

import polars as pl

from iexf.backtest.metrics import with_block_group

MIN_SAMPLES = 200


def naive_point(market: str, horizon: str) -> pl.Expr:
    """The seasonal-naive reference for a horizon, from feature columns only.

    Short horizons: same block on the most recent available day with the target's
    weekday. Long horizons: the same month last year for that block, scaled by the
    year-on-year change in level (unscaled while there are not yet two full years
    of history to measure the change); where last year's month is not available,
    the last 28 days' mean for that block and day type. These fallbacks are part of
    the baseline's definition, not data filling.
    """
    m = market.lower()
    if horizon in ("day_ahead", "week_ahead"):
        return pl.col(f"{m}_naive_same_weekday")
    scaled = pl.col(f"{m}_same_month_last_year") * pl.col(f"{m}_yoy_ratio").fill_null(1.0)
    return pl.coalesce(scaled, pl.col(f"{m}_mean28_daytype"))


@dataclass
class SeasonalNaive:
    """Point forecast = the naive reference; P10 and P90 from its own past errors."""

    market: str
    horizon: str
    name: str = "seasonal_naive"
    _resid: pl.DataFrame | None = field(default=None, repr=False)
    _global: tuple[float, float] = (0.0, 0.0)

    def _lead_bucket(self) -> pl.Expr:
        size = 1 if self.horizon in ("day_ahead", "week_ahead") else 30
        return (pl.col("lead_day") // size).alias("lead_bucket")

    def fit(self, train: pl.DataFrame) -> None:
        """`train`: feature rows of past issues with the realised price in `actual`."""
        if train.is_empty():
            self._resid, self._global = None, (0.0, 0.0)
            return
        df = (
            with_block_group(train)
            .with_columns(naive_point(self.market, self.horizon).alias("_p"), self._lead_bucket())
            .filter(pl.col("_p").is_not_null() & pl.col("actual").is_not_null())
            .with_columns((pl.col("actual") - pl.col("_p")).alias("_r"))
        )
        if df.is_empty():
            self._resid, self._global = None, (0.0, 0.0)
            return
        lo, hi = df["_r"].quantile(0.1), df["_r"].quantile(0.9)
        self._global = (float(lo or 0.0), float(hi or 0.0))
        self._resid = (
            df.group_by("lead_bucket", "block_group")
            .agg(
                pl.col("_r").quantile(0.1).alias("r10"),
                pl.col("_r").quantile(0.9).alias("r90"),
                pl.len().alias("_n"),
            )
            .filter(pl.col("_n") >= MIN_SAMPLES)
            .drop("_n")
        )

    def predict(self, features: pl.DataFrame) -> pl.DataFrame:
        df = with_block_group(features).with_columns(
            naive_point(self.market, self.horizon).alias("q50"), self._lead_bucket()
        )
        if self._resid is not None and self._resid.height:
            df = df.join(self._resid, on=["lead_bucket", "block_group"], how="left")
        else:
            df = df.with_columns(
                pl.lit(None, pl.Float64).alias("r10"), pl.lit(None, pl.Float64).alias("r90")
            )
        return df.select(
            "delivery_date",
            "block",
            (pl.col("q50") + pl.col("r10").fill_null(self._global[0])).alias("q10"),
            "q50",
            (pl.col("q50") + pl.col("r90").fill_null(self._global[1])).alias("q90"),
        )
