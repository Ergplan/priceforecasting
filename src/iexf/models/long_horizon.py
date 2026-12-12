"""Trained competitors to the seasonal curve for month-ahead and year-ahead.

Both learn the price as a ratio to the trailing-year mean at the issue, so that a
change in the general price level between training and use does not carry over:

    actual / mean365  =  f(calendar, lead, seasonal index, shape, recent departure, ...)

`LgbmLong` is gradient-boosted regression for the median, with P10 and P90 from its
errors on training issues it was not fitted on.
`RidgeLong` is a ridge regression on seasonal harmonics and the same ratios. It learns
the departure from the seasonal norm (month index x shape), so that where it has
little to go on it returns to the norm; its inputs are clipped to the range seen in
training so that it does not extrapolate. Its P10 and P90 are the P50 plus quantiles
of its training residuals by lead month and time-of-day group.

Every input is a column of `features.build` for the long horizons, or a ratio of two
of them. A training row exists only once its outcome was public at the fit, so the
longest leads are learned from issues more than a year old.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import lightgbm as lgb
import numpy as np
import polars as pl
from sklearn.linear_model import Ridge

from iexf.backtest.metrics import with_block_group
from iexf.models.common import empty_prediction, matrix
from iexf.models.seasonal_curve import with_recent_shape

MIN_ROWS = 20_000
MAX_ROWS = 150_000  # rows a fit uses; more are thinned evenly
MIN_SAMPLES = 2000
FOLDS = 3  # groups of training issues held out in turn to measure the error band
RIDGE_ALPHA = 10.0
FADES = (10.0, 30.0, 90.0)  # days over which today's departure from the norm fades
CLIP = 3.0  # standard deviations beyond which a ridge input is held
RIDGE_SKIP = ("dow", "month", "x_norm")  # not cyclic, or already the ridge's starting point
CALENDAR = ("dow", "is_weekend", "month", "doy_sin", "doy_cos", "block_sin", "block_cos")


def ratios(df: pl.DataFrame, market: str) -> pl.DataFrame:
    """Level-free inputs: every price column divided by the trailing-year mean."""
    m = market.lower()
    level = pl.col(f"{m}_mean365")
    lead = pl.col("lead_day").cast(pl.Float64)
    anomaly = pl.col(f"{m}_level28") / (level * pl.col(f"{m}_index_now")) - 1
    out = with_recent_shape(df, market).with_columns(
        (lead / 365).alias("x_lead_years"),
        pl.col(f"{m}_month_index").alias("x_month_index"),
        pl.col(f"{m}_index_now").alias("x_index_now"),
        pl.col(f"{m}_shape").alias("x_shape"),
        pl.col("_recent_shape").alias("x_recent_shape"),
        (pl.col(f"{m}_month_index") * pl.col(f"{m}_shape")).alias("x_norm"),
        anomaly.alias("x_anomaly"),
        *[(anomaly * (-lead / tau).exp()).alias(f"x_anomaly_fade{int(tau)}") for tau in FADES],
        ((pl.col("_recent_shape") - pl.col(f"{m}_shape")) * (-lead / 30).exp()).alias(
            "x_shape_shift_fade30"
        ),
        pl.col(f"{m}_yoy_ratio").alias("x_yoy"),
        ((pl.col(f"{m}_yoy_ratio").fill_null(1.0) - 1) * lead / 365).alias("x_yoy_drift"),
        (pl.col(f"{m}_same_month_last_year") / level).alias("x_same_month_last_year"),
        (pl.col(f"{m}_mean28_daytype") / level).alias("x_mean28_daytype"),
    )
    return out.drop("_recent_shape")


def harmonics(df: pl.DataFrame) -> pl.DataFrame:
    """Second annual and second to fourth daily harmonics, and their first cross terms."""
    doy = pl.col("delivery_date").dt.ordinal_day() * (2 * math.pi / 365.25)
    blk = pl.col("block") * (2 * math.pi / 96)
    cols = [(doy * 2).sin().alias("h_doy_sin2"), (doy * 2).cos().alias("h_doy_cos2")]
    for k in (2, 3, 4):
        cols += [(blk * k).sin().alias(f"h_block_sin{k}"), (blk * k).cos().alias(f"h_block_cos{k}")]
    for a, fa in (("sin", doy.sin()), ("cos", doy.cos())):
        for b, fb in (("sin", blk.sin()), ("cos", blk.cos())):
            cols.append((fa * fb).alias(f"h_doy_{a}_block_{b}"))
    cols.append((blk.sin() * pl.col("is_weekend")).alias("h_weekend_block_sin"))
    cols.append((blk.cos() * pl.col("is_weekend")).alias("h_weekend_block_cos"))
    return df.with_columns(cols)


def input_columns(df: pl.DataFrame) -> list[str]:
    """Model inputs present in a prepared frame, in a fixed order."""
    keep = [c for c in CALENDAR if c in df.columns]
    keep += sorted(c for c in df.columns if c.startswith(("x_", "h_")) or c.endswith("_norm"))
    return [c for c in keep if df[c].null_count() < df.height]


def thin(df: pl.DataFrame, limit: int = MAX_ROWS) -> pl.DataFrame:
    """Every k-th row in a fixed order, so that a fit is reproducible."""
    if df.height <= limit:
        return df
    step = -(-df.height // limit)
    return df.sort("issue_time", "delivery_date", "block").gather_every(step)


def _labelled(train: pl.DataFrame, market: str) -> pl.DataFrame:
    level = pl.col(f"{market.lower()}_mean365")
    if train.is_empty() or f"{market.lower()}_mean365" not in train.columns:
        return pl.DataFrame()
    return (
        ratios(train, market)
        .filter(pl.col("actual").is_not_null() & level.is_not_null() & (level > 0))
        .with_columns((pl.col("actual") / level).alias("_y"))
    )


def _booster(seed: int) -> lgb.LGBMRegressor:
    return lgb.LGBMRegressor(
        objective="quantile",
        alpha=0.5,
        n_estimators=200,
        learning_rate=0.05,
        num_leaves=31,
        min_child_samples=200,
        subsample=0.8,
        subsample_freq=1,
        colsample_bytree=0.8,
        reg_lambda=1.0,
        random_state=seed,
        n_jobs=4,
        verbose=-1,
    )


def residual_bands(scored: pl.DataFrame) -> tuple[pl.DataFrame, tuple[float, float]]:
    """P10 and P90 of the residual `_r` by lead month and time-of-day group, and overall."""
    scored = with_block_group(scored).with_columns((pl.col("lead_day") // 30).alias("lead_month"))
    overall = (float(scored["_r"].quantile(0.1) or 0.0), float(scored["_r"].quantile(0.9) or 0.0))
    bands = (
        scored.group_by("lead_month", "block_group")
        .agg(
            pl.col("_r").quantile(0.1).alias("r10"),
            pl.col("_r").quantile(0.9).alias("r90"),
            pl.len().alias("_n"),
        )
        .filter(pl.col("_n") >= MIN_SAMPLES // 4)
        .drop("_n")
    )
    return bands, overall


def with_bands(
    data: pl.DataFrame, centre: np.ndarray, bands: pl.DataFrame, overall: tuple[float, float]
) -> pl.DataFrame:
    """P10, P50, P90 in ratio units from a centre and residual bands, row order kept."""
    return (
        with_block_group(data)
        .with_columns(pl.Series("_c", centre), (pl.col("lead_day") // 30).alias("lead_month"))
        .join(bands, on=["lead_month", "block_group"], how="left", maintain_order="left")
        .with_columns(
            (pl.col("_c") + pl.col("r10").fill_null(overall[0])).alias("_q10"),
            (pl.col("_c") + pl.col("r90").fill_null(overall[1])).alias("_q90"),
        )
    )


@dataclass
class LgbmLong:
    """P50 from boosted trees; P10 and P90 from its errors on issues it was not fitted on.

    The training issues are split into `FOLDS` groups; each group is forecast by a model
    fitted on the others, and the quantiles of those errors, by lead month and time-of-day
    group, are the band. (Quantile trees fitted directly gave bands that held 40% of
    outcomes at year-ahead instead of 80%.)
    """

    market: str
    horizon: str
    name: str = "lgbm_long"
    seed: int = 7
    fitted_on: dict = field(default_factory=dict)
    _columns: list[str] = field(default_factory=list, repr=False)
    _model: lgb.LGBMRegressor | None = field(default=None, repr=False)
    _bands: pl.DataFrame | None = field(default=None, repr=False)
    _global: tuple[float, float] = (0.0, 0.0)

    def fit(self, train: pl.DataFrame) -> None:
        self._model, self._bands, self._columns, self.fitted_on = None, None, [], {}
        data = _labelled(train, self.market)
        if data.height < MIN_ROWS:
            return
        data = thin(data)
        self._columns = input_columns(data)
        x, y = matrix(data, self._columns), data["_y"].to_numpy()
        issues = data["issue_time"].unique().sort()
        fold_of = pl.DataFrame({"issue_time": issues, "_fold": np.arange(issues.len()) % FOLDS})
        fold = data.join(fold_of, on="issue_time", how="left", maintain_order="left")[
            "_fold"
        ].to_numpy()
        resid = np.full(data.height, np.nan)
        if issues.len() >= FOLDS:
            for k in range(FOLDS):
                held = fold == k
                part = _booster(self.seed).fit(x[~held], y[~held])
                resid[held] = y[held] - np.asarray(part.predict(x[held]))
        self._model = _booster(self.seed).fit(x, y)
        if np.isnan(resid).all():  # too few issues to hold any out
            resid = y - np.asarray(self._model.predict(x))
        self._bands, self._global = residual_bands(data.with_columns(pl.Series("_r", resid)))
        self.fitted_on = {"rows": data.height, "issues": issues.len()}

    def predict(self, features: pl.DataFrame) -> pl.DataFrame:
        if self._model is None or self._bands is None:
            return empty_prediction(features)
        data = ratios(features, self.market)
        level = pl.col(f"{self.market.lower()}_mean365")
        centre = np.asarray(self._model.predict(matrix(data, self._columns)))
        return with_bands(data, centre, self._bands, self._global).select(
            "delivery_date",
            "block",
            (pl.col("_q10") * level).alias("q10"),
            (pl.col("_c") * level).alias("q50"),
            (pl.col("_q90") * level).alias("q90"),
        )


@dataclass
class RidgeLong:
    market: str
    horizon: str
    name: str = "ridge_long"
    fitted_on: dict = field(default_factory=dict)
    _columns: list[str] = field(default_factory=list, repr=False)
    _median: np.ndarray | None = field(default=None, repr=False)
    _mean: np.ndarray | None = field(default=None, repr=False)
    _std: np.ndarray | None = field(default=None, repr=False)
    _model: Ridge | None = field(default=None, repr=False)
    _resid: pl.DataFrame | None = field(default=None, repr=False)
    _global: tuple[float, float] = (0.0, 0.0)

    def _design(self, data: pl.DataFrame) -> np.ndarray:
        assert self._median is not None and self._mean is not None and self._std is not None
        x = matrix(data, self._columns)
        x = np.where(np.isnan(x), self._median, x)
        return np.clip((x - self._mean) / self._std, -CLIP, CLIP)

    def fit(self, train: pl.DataFrame) -> None:
        self._model, self._resid, self.fitted_on = None, None, {}
        data = _labelled(train, self.market)
        if data.height < MIN_ROWS:
            return
        data = harmonics(thin(data.filter(pl.col("x_norm").is_not_null())))
        if data.height < MIN_ROWS:
            return
        self._columns = [c for c in input_columns(data) if c not in RIDGE_SKIP]
        raw = matrix(data, self._columns)
        self._median = np.nanmedian(raw, axis=0)
        filled = np.where(np.isnan(raw), self._median, raw)
        self._mean = filled.mean(axis=0)
        std = filled.std(axis=0)
        self._std = np.where(std > 0, std, 1.0)
        y = (data["_y"] - data["x_norm"]).to_numpy()
        self._model = Ridge(alpha=RIDGE_ALPHA)
        design = self._design(data)
        self._model.fit(design, y)
        scored = with_block_group(data).with_columns(
            pl.Series("_r", y - self._model.predict(design)),
            (pl.col("lead_day") // 30).alias("lead_month"),
        )
        self._global = (
            float(scored["_r"].quantile(0.1) or 0.0),
            float(scored["_r"].quantile(0.9) or 0.0),
        )
        self._resid = (
            scored.group_by("lead_month", "block_group")
            .agg(
                pl.col("_r").quantile(0.1).alias("r10"),
                pl.col("_r").quantile(0.9).alias("r90"),
                pl.len().alias("_n"),
            )
            .filter(pl.col("_n") >= MIN_SAMPLES // 4)
            .drop("_n")
        )
        self.fitted_on = {"rows": data.height, "issues": data["issue_time"].n_unique()}

    def predict(self, features: pl.DataFrame) -> pl.DataFrame:
        if self._model is None or self._resid is None:
            return empty_prediction(features)
        data = harmonics(ratios(features, self.market))
        level = pl.col(f"{self.market.lower()}_mean365")
        centre = self._model.predict(self._design(data))
        out = (
            with_block_group(data)
            .with_columns(
                (pl.Series("_c", centre) + pl.col("x_norm")).alias("_c"),
                (pl.col("lead_day") // 30).alias("lead_month"),
            )
            .join(self._resid, on=["lead_month", "block_group"], how="left")
        )
        return out.select(
            "delivery_date",
            "block",
            ((pl.col("_c") + pl.col("r10").fill_null(self._global[0])) * level).alias("q10"),
            (pl.col("_c") * level).alias("q50"),
            ((pl.col("_c") + pl.col("r90").fill_null(self._global[1])) * level).alias("q90"),
        )
