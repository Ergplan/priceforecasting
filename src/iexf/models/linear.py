"""LEAR-style model: a lasso on asinh-transformed prices, one per time-of-day group.

Nulls are replaced by the training median of the column (a model input rule, the
stored data is untouched); columns with no value in training are left out. P10 and
P90 are the P50 plus quantiles of the model's training residuals in transformed
space, by time-of-day group.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import polars as pl
from sklearn.linear_model import Lasso

from iexf.backtest.metrics import with_block_group
from iexf.models.common import (
    empty_prediction,
    feature_columns,
    frame,
    from_model_space,
    lead_groups,
    matrix,
    to_model_space,
)

MIN_ROWS = 500
ALPHA = 0.002
PRICE_HINTS = ("lag", "mean", "max", "min", "naive", "same_month", "spread")


def _is_price(column: str) -> bool:
    return any(h in column for h in PRICE_HINTS) and "mcv" not in column and "ratio" not in column


@dataclass
class _Fit:
    columns: list[str]
    median: np.ndarray
    mean: np.ndarray
    std: np.ndarray
    model: Lasso
    resid: tuple[float, float]

    def design(self, df: pl.DataFrame) -> np.ndarray:
        x = matrix(df, self.columns)
        for j, column in enumerate(self.columns):
            if _is_price(column):
                x[:, j] = to_model_space(x[:, j])
        x = np.where(np.isnan(x), self.median, x)
        return (x - self.mean) / self.std


@dataclass
class Lear:
    market: str
    horizon: str
    name: str = "lear"
    _fits: dict[tuple[int, int, str], _Fit] = field(default_factory=dict, repr=False)

    def fit(self, train: pl.DataFrame) -> None:
        self._fits = {}
        if train.is_empty():
            return
        train = with_block_group(train.filter(pl.col("actual").is_not_null()))
        for lo, hi in lead_groups(self.horizon):
            for (group,), part in train.filter(pl.col("lead_day").is_between(lo, hi)).group_by(
                "block_group", maintain_order=True
            ):
                if part.height < MIN_ROWS:
                    continue
                columns = [c for c in feature_columns(part) if part[c].null_count() < part.height]
                raw = matrix(part, columns)
                for j, column in enumerate(columns):
                    if _is_price(column):
                        raw[:, j] = to_model_space(raw[:, j])
                median = np.nanmedian(raw, axis=0)
                filled = np.where(np.isnan(raw), median, raw)
                mean, std = filled.mean(axis=0), filled.std(axis=0)
                std = np.where(std > 0, std, 1.0)
                y = to_model_space(part["actual"].to_numpy())
                model = Lasso(alpha=ALPHA, max_iter=5000)
                model.fit((filled - mean) / std, y)
                resid = y - model.predict((filled - mean) / std)
                self._fits[(lo, hi, str(group))] = _Fit(
                    columns,
                    median,
                    mean,
                    std,
                    model,
                    (float(np.quantile(resid, 0.1)), float(np.quantile(resid, 0.9))),
                )

    def predict(self, features: pl.DataFrame) -> pl.DataFrame:
        parts = []
        grouped = with_block_group(features)
        for lo, hi in lead_groups(self.horizon):
            for (group,), part in grouped.filter(pl.col("lead_day").is_between(lo, hi)).group_by(
                "block_group", maintain_order=True
            ):
                fit = self._fits.get((lo, hi, str(group)))
                if fit is None:
                    parts.append(empty_prediction(part))
                    continue
                center = fit.model.predict(fit.design(part))
                q = np.column_stack(
                    [
                        from_model_space(center + fit.resid[0]),
                        from_model_space(center),
                        from_model_space(center + fit.resid[1]),
                    ]
                )
                parts.append(frame(part, q))
        return pl.concat(parts) if parts else empty_prediction(features)
