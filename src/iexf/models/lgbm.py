"""LightGBM quantile models, one per quantile and lead-day group, with a cap classifier.

`LgbmQuantile` forecasts a market directly. `LgbmSpread` forecasts GDAM as a DAM
median forecast plus a modelled GDAM minus DAM spread. Both train on the asinh
transform of the target, and both treat the cap as a separate event: a classifier
gives the probability that a block clears at the cap, and the quantile on the far
side of that probability is moved to the cap.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta

import lightgbm as lgb
import numpy as np
import polars as pl

from iexf.models.common import (
    QUANTILES,
    empty_prediction,
    feature_columns,
    frame,
    from_model_space,
    lead_groups,
    matrix,
    to_model_space,
)

MIN_ROWS = 2000
MIN_CAP_EVENTS = 50
# Interval calibration: the boosters' own P10 and P90 are too narrow out of sample, so a
# first fit that never sees the last CAL_DAYS of training issues is scored on them and the
# interval is widened (or narrowed) by the amount that would have covered COVER of them.
CAL_DAYS = 60
CAL_BIN_BLOCKS = 16  # one offset per four hours of the day
MIN_CAL_ROWS = 200  # per bin
COVER = 0.8
PARAMS = {
    "n_estimators": 200,
    "learning_rate": 0.05,
    "num_leaves": 31,
    "min_child_samples": 40,
    "subsample": 0.8,
    "subsample_freq": 1,
    "colsample_bytree": 0.8,
    "n_jobs": 4,
    "verbose": -1,
    "deterministic": True,
    "force_row_wise": True,
}


@dataclass
class _Group:
    """The fitted boosters for one lead-day group."""

    columns: list[str]
    quantile: dict[float, lgb.LGBMRegressor]
    cap: lgb.LGBMClassifier | None
    center: lgb.LGBMRegressor | None = None  # LgbmSpread: the DAM median model
    widen: np.ndarray | None = None  # LgbmQuantile: model-space interval offset per bin


def _fit_quantiles(
    x: np.ndarray, y: np.ndarray, seed: int, levels: tuple[float, ...] = QUANTILES
) -> dict[float, lgb.LGBMRegressor]:
    out = {}
    for q in levels:
        m = lgb.LGBMRegressor(objective="quantile", alpha=q, random_state=seed, **PARAMS)
        m.fit(x, y)
        out[q] = m
    return out


def _fit_cap(x: np.ndarray, at_cap: np.ndarray, seed: int) -> lgb.LGBMClassifier | None:
    events = int(at_cap.sum())
    if events < MIN_CAP_EVENTS or events > len(at_cap) - MIN_CAP_EVENTS:
        return None
    m = lgb.LGBMClassifier(objective="binary", random_state=seed, **PARAMS)
    m.fit(x, at_cap.astype(int))
    return m


def _apply_cap(q: np.ndarray, p_cap: np.ndarray | None, cap: np.ndarray) -> np.ndarray:
    """Move to the cap each quantile that the cap probability says is at the cap.

    If P(at cap) = p, the price's quantile function equals the cap above level 1 - p.
    """
    if p_cap is None:
        return q
    q = q.copy()
    for j, level in enumerate(QUANTILES):
        q[:, j] = np.where(p_cap > 1 - level, cap, q[:, j])
    return q


def _p_cap(model: lgb.LGBMClassifier | None, x: np.ndarray) -> np.ndarray | None:
    return None if model is None else np.asarray(model.predict_proba(x))[:, 1]


def _bins(blocks: np.ndarray) -> np.ndarray:
    return (blocks - 1) // CAL_BIN_BLOCKS


def _calibrate(part: pl.DataFrame, columns: list[str], seed: int) -> np.ndarray | None:
    """Conformal interval offsets (model space) per time-of-day bin.

    Fits P10 and P90 on the training issues up to CAL_DAYS before the newest one, scores
    the later issues, and returns for each bin the amount by which the interval has to
    grow on both sides to hold COVER of those outcomes. Blocks that cleared at the cap are
    left out: the cap classifier deals with them. Only rows of the training frame are used,
    so nothing after the issue time enters.
    """
    if "issue_time" not in part.columns:
        return None
    cut = part["issue_time"].max() - timedelta(days=CAL_DAYS)  # type: ignore[operator]
    early = part.filter(pl.col("issue_time") <= cut)
    late = part.filter((pl.col("issue_time") > cut) & (pl.col("actual") < pl.col("cap") - 0.5))
    if early.height < MIN_ROWS or late.is_empty():
        return None
    ends = (QUANTILES[0], QUANTILES[-1])
    fitted = _fit_quantiles(
        matrix(early, columns), to_model_space(early["actual"].to_numpy()), seed, ends
    )
    x = matrix(late, columns)
    y = to_model_space(late["actual"].to_numpy())
    low = np.asarray(fitted[ends[0]].predict(x))
    high = np.asarray(fitted[ends[1]].predict(x))
    score = np.maximum(low - y, y - high)
    bins = _bins(late["block"].to_numpy())
    out = np.zeros(96 // CAL_BIN_BLOCKS)
    for b in range(len(out)):
        s = score[bins == b]
        if len(s) >= MIN_CAL_ROWS:
            out[b] = float(np.quantile(s, min(1.0, COVER * (1 + 1 / len(s)))))
    return out


def _in_group(df: pl.DataFrame, lo: int, hi: int) -> pl.DataFrame:
    return df.filter(pl.col("lead_day").is_between(lo, hi))


@dataclass
class LgbmQuantile:
    market: str
    horizon: str
    name: str = "lgbm"
    seed: int = 7
    calibrate: bool = True
    _groups: dict[tuple[int, int], _Group] = field(default_factory=dict, repr=False)

    def fit(self, train: pl.DataFrame) -> None:
        self._groups = {}
        if train.is_empty():
            return
        train = train.filter(pl.col("actual").is_not_null())
        for lo, hi in lead_groups(self.horizon):
            part = _in_group(train, lo, hi)
            if part.height < MIN_ROWS:
                continue
            columns = feature_columns(part)
            x = matrix(part, columns)
            y = part["actual"].to_numpy()
            at_cap = y >= part["cap"].to_numpy() - 0.5
            self._groups[(lo, hi)] = _Group(
                columns,
                _fit_quantiles(x, to_model_space(y), self.seed),
                _fit_cap(x, at_cap, self.seed),
                widen=_calibrate(part, columns, self.seed) if self.calibrate else None,
            )

    def predict(self, features: pl.DataFrame) -> pl.DataFrame:
        parts = []
        for lo, hi in lead_groups(self.horizon):
            part = _in_group(features, lo, hi)
            if part.is_empty():
                continue
            group = self._groups.get((lo, hi))
            if group is None:
                parts.append(empty_prediction(part))
                continue
            x = matrix(part, group.columns)
            raw = np.column_stack(
                [np.asarray(group.quantile[level].predict(x)) for level in QUANTILES]
            )
            if group.widen is not None:
                grow = group.widen[_bins(part["block"].to_numpy())]
                raw[:, 0] = np.minimum(raw[:, 0] - grow, raw[:, 1])
                raw[:, -1] = np.maximum(raw[:, -1] + grow, raw[:, 1])
            q = from_model_space(raw)
            p_cap = _p_cap(group.cap, x)
            parts.append(frame(part, _apply_cap(q, p_cap, part["cap"].to_numpy())))
        return pl.concat(parts) if parts else empty_prediction(features)

    def importance(self) -> pl.DataFrame:
        """Share of total split gain per feature in the median models."""
        rows: dict[str, float] = {}
        for group in self._groups.values():
            gain = group.quantile[0.5].booster_.feature_importance(importance_type="gain")
            for column, g in zip(group.columns, gain, strict=True):
                rows[column] = rows.get(column, 0.0) + float(g)
        total = sum(rows.values()) or 1.0
        return pl.DataFrame(
            {"feature": list(rows), "gain_share": [v / total for v in rows.values()]}
        ).sort("gain_share", descending=True)


@dataclass
class LgbmSpread:
    """GDAM as a DAM median forecast plus quantiles of the GDAM minus DAM spread."""

    market: str
    horizon: str
    name: str = "lgbm_spread"
    seed: int = 7
    _groups: dict[tuple[int, int], _Group] = field(default_factory=dict, repr=False)

    def fit(self, train: pl.DataFrame) -> None:
        self._groups = {}
        if train.is_empty():
            return
        train = train.filter(
            pl.col("actual_dam").is_not_null() & pl.col("actual_gdam").is_not_null()
        )
        for lo, hi in lead_groups(self.horizon):
            part = _in_group(train, lo, hi)
            if part.height < MIN_ROWS:
                continue
            columns = feature_columns(part)
            x = matrix(part, columns)
            dam, gdam = part["actual_dam"].to_numpy(), part["actual_gdam"].to_numpy()
            center = lgb.LGBMRegressor(
                objective="quantile", alpha=0.5, random_state=self.seed, **PARAMS
            )
            center.fit(x, to_model_space(dam))
            self._groups[(lo, hi)] = _Group(
                columns,
                _fit_quantiles(x, to_model_space(gdam - dam), self.seed),
                _fit_cap(x, gdam >= part["cap"].to_numpy() - 0.5, self.seed),
                center,
            )

    def predict(self, features: pl.DataFrame) -> pl.DataFrame:
        parts = []
        for lo, hi in lead_groups(self.horizon):
            part = _in_group(features, lo, hi)
            if part.is_empty():
                continue
            group = self._groups.get((lo, hi))
            if group is None or group.center is None:
                parts.append(empty_prediction(part))
                continue
            x = matrix(part, group.columns)
            dam = from_model_space(np.asarray(group.center.predict(x)))
            q = np.column_stack(
                [
                    dam + from_model_space(np.asarray(group.quantile[level].predict(x)))
                    for level in QUANTILES
                ]
            )
            p_cap = _p_cap(group.cap, x)
            parts.append(frame(part, _apply_cap(q, p_cap, part["cap"].to_numpy())))
        return pl.concat(parts) if parts else empty_prediction(features)
