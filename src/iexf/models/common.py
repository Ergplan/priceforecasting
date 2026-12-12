"""Pieces shared by the trained models: feature selection, target transform, lead groups."""

from __future__ import annotations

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
