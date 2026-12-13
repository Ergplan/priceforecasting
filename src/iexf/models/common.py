"""Pieces shared by the trained models: feature selection, target transform, lead groups."""

from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
import polars as pl

QUANTILES = (0.1, 0.5, 0.9)
SCALE = 1000.0  # Rs/MWh; asinh is close to linear below it and logarithmic above
NOT_FEATURES = {
    "delivery_date",
    "market",
    "issue_time",
    "valid_time",
    "valid_time_mean",
    "actual",
    "actual_dam",
    "actual_gdam",
}
# Days before the newest training issue at which a long-horizon model is re-fitted on
# what was public then, to measure its error on the issues that followed.
FORWARD_CUTS = (548, 456, 365, 274, 183, 91)

BAND_MIN_ROWS = 500  # rows a lead month and time-of-day group needs for its own band
BAND_COVERAGE = 0.8  # share of outcomes P10 to P90 is meant to hold

LEAD_GROUPS = {
    "day_ahead": [(1, 1)],
    "week_ahead": [(2, 3), (4, 8)],
}


def feature_columns(df: pl.DataFrame) -> list[str]:
    """Numeric columns a model may learn from, in a fixed order."""
    return sorted(c for c, t in df.schema.items() if c not in NOT_FEATURES and t.is_numeric())


def matrix(df: pl.DataFrame, columns: list[str]) -> np.ndarray:
    """Feature matrix with nulls as NaN; a column the frame lacks is all NaN."""
    present = set(df.columns)
    return df.select(
        (pl.col(c) if c in present else pl.lit(None)).cast(pl.Float64).alias(c) for c in columns
    ).to_numpy()


def to_model_space(price: np.ndarray) -> np.ndarray:
    """Variance-stabilising transform of a price (or a price difference)."""
    return np.arcsinh(price / SCALE)


def from_model_space(value: np.ndarray) -> np.ndarray:
    return np.sinh(value) * SCALE


def lead_groups(horizon: str) -> list[tuple[int, int]]:
    if horizon not in LEAD_GROUPS:
        raise ValueError(f"no trained short-horizon model for horizon {horizon}")
    return LEAD_GROUPS[horizon]


def empty_prediction(features: pl.DataFrame) -> pl.DataFrame:
    """A model that could not be fitted says so with nulls; it never invents a value."""
    null = pl.lit(None, pl.Float64)
    return features.select(
        "delivery_date", "block", null.alias("q10"), null.alias("q50"), null.alias("q90")
    )


def frame(features: pl.DataFrame, q: np.ndarray) -> pl.DataFrame:
    """Prediction frame from an (n, 3) array, with the quantiles put in order."""
    q = np.sort(q, axis=1)
    return features.select("delivery_date", "block").with_columns(
        pl.Series("q10", q[:, 0]), pl.Series("q50", q[:, 1]), pl.Series("q90", q[:, 2])
    )


def forward_blocks(data: pl.DataFrame) -> list[tuple[np.ndarray, np.ndarray]]:
    """Pairs of row masks (fit, score) that replay past forecasts inside a training frame.

    For each cut date the fit rows are those of issues before the cut whose delivery day
    had passed by the cut, and the score rows are those of the issues from the cut up to
    the next one. An error measured this way is the error of a forecast made without
    the outcome of any day it was scored on, or of any later day; errors on held-out
    issues that share delivery days with the fitted ones are far too small.
    """
    if data.is_empty():
        return []
    last = data["issue_time"].max()
    assert isinstance(last, datetime)
    cuts = [last - timedelta(days=d) for d in FORWARD_CUTS]
    out = []
    for cut, end in zip(cuts, [*cuts[1:], None], strict=True):
        issued = pl.col("issue_time")
        fit = (issued < cut) & (pl.col("delivery_date") < cut.date())
        score = (issued >= cut) if end is None else (issued >= cut) & (issued < end)
        masks = data.select(fit.alias("fit"), score.alias("score"))
        if masks["fit"].any() and masks["score"].any():
            out.append((masks["fit"].to_numpy(), masks["score"].to_numpy()))
    return out


def _quantile_bands(scored: pl.DataFrame) -> tuple[pl.DataFrame, pl.DataFrame]:
    """P10 and P90 of `_r` by lead month and time-of-day group, and by lead month."""
    q = [pl.col("_r").quantile(0.1).alias("lo"), pl.col("_r").quantile(0.9).alias("hi")]
    by_group = (
        scored.group_by("lead_month", "block_group")
        .agg(*q, pl.len().alias("_n"))
        .filter(pl.col("_n") >= BAND_MIN_ROWS)
        .drop("_n")
    )
    by_lead = scored.group_by("lead_month").agg(
        pl.col("_r").quantile(0.1).alias("lo_lead"), pl.col("_r").quantile(0.9).alias("hi_lead")
    )
    return by_group, by_lead


def _miss(rows: pl.DataFrame, by_group: pl.DataFrame, by_lead: pl.DataFrame) -> pl.DataFrame:
    """How far each `_r` falls outside its band, in half-widths (negative: inside)."""
    return (
        rows.join(by_group, on=["lead_month", "block_group"], how="left")
        .join(by_lead, on="lead_month", how="inner")
        .with_columns(
            pl.col("lo").fill_null(pl.col("lo_lead")), pl.col("hi").fill_null(pl.col("hi_lead"))
        )
        .with_columns(((pl.col("hi") - pl.col("lo")) / 2).alias("_w"))
        .filter(pl.col("_w") > 0)
        .with_columns(
            (
                pl.max_horizontal(pl.col("lo") - pl.col("_r"), pl.col("_r") - pl.col("hi"))
                / pl.col("_w")
            ).alias("_miss")
        )
    )


def error_bands(scored: pl.DataFrame) -> tuple[pl.DataFrame, tuple[float, float]]:
    """Bands for a long-horizon forecast from the errors `_r` of replayed past forecasts.

    `scored` has `issue_time`, `lead_month`, `block_group` and `_r`. The band of a lead
    month and time-of-day group starts as the P10 and P90 of its errors. Errors of
    forecasts issued close together move together, so quantiles taken over one stretch
    of issues are too narrow for the next. That is measured and put back: for each lead
    month the band of the older half of the issues is tried on the newer half, and the
    final band is widened on both sides by the number of half-widths that would have
    made the older band hold `BAND_COVERAGE` of the newer outcomes (never narrowed).

    Returns (lead_month, block_group, r10, r90) and the pooled (r10, r90) for a group
    with too few rows.
    """
    order = (
        scored.select("lead_month", "issue_time")
        .unique()
        .with_columns(
            (pl.col("issue_time").rank("ordinal").over("lead_month") - 1).alias("_i"),
            pl.len().over("lead_month").alias("_k"),
        )
    )
    rows = scored.join(order, on=["lead_month", "issue_time"], how="left")
    splittable = rows.filter(pl.col("_k") >= 4)
    older = splittable.filter(pl.col("_i") < pl.col("_k") // 2)
    newer = splittable.filter(pl.col("_i") >= pl.col("_k") // 2)
    miss = _miss(newer, *_quantile_bands(older)) if older.height else pl.DataFrame()
    pooled = 0.0
    widen = pl.DataFrame(schema={"lead_month": scored.schema["lead_month"], "_c": pl.Float64})
    if miss.height:
        pooled = max(0.0, float(miss["_miss"].quantile(BAND_COVERAGE) or 0.0))
        widen = (
            miss.group_by("lead_month")
            .agg(pl.col("_miss").quantile(BAND_COVERAGE).alias("_c"), pl.len().alias("_n"))
            .filter(pl.col("_n") >= BAND_MIN_ROWS)
            .select("lead_month", pl.col("_c").clip(lower_bound=0.0))
        )
    by_group, _ = _quantile_bands(scored)
    half = (pl.col("hi") - pl.col("lo")) / 2
    c = pl.col("_c").fill_null(pooled)
    bands = by_group.join(widen, on="lead_month", how="left").select(
        "lead_month",
        "block_group",
        (pl.col("lo") - c * half).alias("r10"),
        (pl.col("hi") + c * half).alias("r90"),
    )
    lo = float(scored["_r"].quantile(0.1) or 0.0)
    hi = float(scored["_r"].quantile(0.9) or 0.0)
    extra = pooled * (hi - lo) / 2
    return bands, (lo - extra, hi + extra)
