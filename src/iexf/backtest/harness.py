"""Rolling-origin backtest. Every historical issue is built exactly as production would.

The harness is the only thing a model touches: it gets feature rows from
`features.build` for the issue being forecast, and, when it is refitted, feature rows
of earlier issues joined to the prices that were available at the refit time.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from functools import cache
from pathlib import Path
from typing import Protocol

import polars as pl
import yaml

from iexf import features
from iexf.features import DataView
from iexf.ingest.iex import IST
from iexf.models.baseline import naive_point

ROOT = Path(__file__).resolve().parents[3]
FeatureFn = Callable[[DataView, datetime, str, str], pl.DataFrame]
KEY = ["delivery_date", "block"]


class Model(Protocol):
    name: str

    def fit(self, train: pl.DataFrame) -> None: ...
    def predict(self, features: pl.DataFrame) -> pl.DataFrame: ...


class LeakageError(RuntimeError):
    """A forecast changed when only data from after its issue time was changed."""


@cache
def schedule_spec() -> dict:
    return yaml.safe_load((ROOT / "config/horizons.yaml").read_text())


def issue_times(horizon: str, start: date, end: date) -> list[datetime]:
    """Issue instants for a horizon between two dates, as production would issue."""
    spec = schedule_spec()
    kind = spec["schedule"][horizon]
    out = []
    day = start
    while day <= end:
        if kind == "daily" or day.day in spec["retrain_days"]:
            out.append(
                datetime.combine(day, datetime.min.time(), IST).replace(hour=spec["issue_hour"])
            )
        day += timedelta(days=1)
    return out


def is_refit_day(issue: datetime) -> bool:
    return issue.astimezone(IST).day in schedule_spec()["retrain_days"]


def bound(pred: pl.DataFrame, caps: pl.DataFrame, market: str) -> pl.DataFrame:
    """Clip to the floor and cap in force on each delivery date, and uncross quantiles."""
    rule = caps.filter(pl.col("market") == market)
    out = (
        pred.join(rule, how="cross")
        .filter(
            (pl.col("delivery_date") >= pl.col("valid_from"))
            & (pl.col("delivery_date") <= pl.col("valid_to"))
        )
        .with_columns(
            pl.col(c).clip(pl.col("floor"), pl.col("cap"))
            for c in ("q10", "q50", "q90", "naive")
            if c in pred.columns
        )
        .with_columns(
            pl.min_horizontal("q10", "q50").alias("q10"),
            pl.max_horizontal("q50", "q90").alias("q90"),
        )
        .drop("market", "valid_from", "valid_to", "floor")
    )
    if out.height != pred.height:
        raise ValueError("a forecast row has no market rule, or more than one")
    return out


@dataclass
class BacktestResult:
    model: str
    market: str
    horizon: str
    forecasts: pl.DataFrame  # issue_time, delivery_date, block, lead_day, q10, q50, q90,
    #                          naive, cap, actual (null where the outcome is not known)
    refits: int
    skipped: int = 0  # scheduled issues in the scored window with no forecast
    train_days: int = 365


def with_cap(df: pl.DataFrame, caps: pl.DataFrame, market: str) -> pl.DataFrame:
    """Add the cap in force on each delivery date (regulation, known in advance)."""
    rule = caps.filter(pl.col("market") == market).select("valid_from", "valid_to", "cap")
    out = (
        df.join(rule, how="cross")
        .filter(
            (pl.col("delivery_date") >= pl.col("valid_from"))
            & (pl.col("delivery_date") <= pl.col("valid_to"))
        )
        .drop("valid_from", "valid_to")
    )
    if out.height != df.height:
        raise ValueError("a target row has no market rule, or more than one")
    return out


def training_frame(
    frames: list[pl.DataFrame], view: DataView, market: str, issue: datetime
) -> pl.DataFrame:
    """Feature rows of earlier issues joined to the outcomes already public at `issue`.

    `actual` is the realised price of `market`; `actual_dam` and `actual_gdam` are
    there for models that forecast one market through the other.
    """
    if not frames:
        return pl.DataFrame()
    public = view.prices.filter(pl.col("available_at") <= issue.astimezone(UTC))
    out = pl.concat(frames, how="diagonal_relaxed").join(
        public.filter(pl.col("market") == market).select(*KEY, pl.col("price").alias("actual")),
        on=KEY,
        how="inner",
    )
    for other in ("DAM", "GDAM"):
        out = out.join(
            public.filter(pl.col("market") == other).select(
                *KEY, pl.col("price").alias(f"actual_{other.lower()}")
            ),
            on=KEY,
            how="left",
        )
    return out


def run_many(
    models: list[Model],
    view: DataView,
    market: str,
    horizon: str,
    start: date,
    end: date,
    train_days: int = 365,
    feature_fn: FeatureFn = features.build,
    log: Callable[[str], None] = lambda _: None,
) -> list[BacktestResult]:
    """Issue `horizon` forecasts for `market` from every model at every scheduled time.

    Features are built once per issue and shared by the models. Features for issues
    in the `train_days` before `start` are built first so the first fit has data.
    Each model is refitted on the first issue and on each retrain day, on outcomes
    public at that moment.
    """
    warmup = issue_times(horizon, start - timedelta(days=train_days), start - timedelta(days=1))
    scored = issue_times(horizon, start, end)
    if not scored:
        raise ValueError(f"no {horizon} issue is scheduled between {start} and {end}")
    cache_: dict[datetime, pl.DataFrame] = {}
    outputs: list[list[pl.DataFrame]] = [[] for _ in models]
    refits = 0
    skipped = 0
    for n, issue in enumerate([*warmup, *scored]):
        try:
            feats = with_cap(feature_fn(view, issue, horizon, market), view.caps, market)
        except ValueError as exc:  # e.g. not enough history to have a latest day
            log(f"{issue.date()}: no features ({exc})")
            skipped += issue >= scored[0]
            continue
        cache_[issue] = feats
        if issue < scored[0]:
            continue
        if refits == 0 or is_refit_day(issue):
            frames = [
                f for t, f in cache_.items() if issue - timedelta(days=train_days) <= t < issue
            ]
            train = training_frame(frames, view, market, issue)
            for model in models:
                model.fit(train)
            refits += 1
        naive = feats.select(
            *KEY, "lead_day", "issue_time", naive_point(market, horizon).alias("naive")
        )
        for model, out in zip(models, outputs, strict=True):
            pred = model.predict(feats)
            if pred.height != feats.height or pred.select(KEY).is_duplicated().any():
                raise ValueError(f"{model.name} did not return one row per target block")
            pred = pred.select(*KEY, "q10", "q50", "q90").join(naive, on=KEY, how="inner")
            out.append(bound(pred.filter(pl.col("q50").is_not_null()), view.caps, market))
        if n % 100 == 0:
            log(f"{market} {horizon}: issued {issue.date()}")
        for old in [t for t in cache_ if t < issue - timedelta(days=train_days + 1)]:
            del cache_[old]
    actual = view.prices.filter(pl.col("market") == market).select(
        *KEY, pl.col("price").alias("actual")
    )
    results = []
    for model, out in zip(models, outputs, strict=True):
        forecasts = pl.concat(out) if out else pl.DataFrame()
        if forecasts.height:
            forecasts = forecasts.join(actual, on=KEY, how="left")
        results.append(
            BacktestResult(model.name, market, horizon, forecasts, refits, skipped, train_days)
        )
    return results


def run(
    model: Model,
    view: DataView,
    market: str,
    horizon: str,
    start: date,
    end: date,
    train_days: int = 365,
    feature_fn: FeatureFn = features.build,
    log: Callable[[str], None] = lambda _: None,
) -> BacktestResult:
    """`run_many` for one model."""
    return run_many([model], view, market, horizon, start, end, train_days, feature_fn, log)[0]


def corrupt_after(view: DataView, instant: datetime) -> DataView:
    """A copy of the view in which everything not yet available at `instant` is changed."""
    fut = pl.col("available_at") > instant.astimezone(UTC)
    return DataView(
        view.prices.with_columns(
            pl.when(fut).then(pl.col("price") * 1.7 + 311).otherwise(pl.col("price")).alias("price")
        ),
        view.weather.with_columns(
            pl.when(fut).then(pl.col("value") + 25).otherwise(pl.col("value")).alias("value")
        ),
        view.curves.with_columns(
            pl.when(fut)
            .then(pl.col("cumulative_mw") * 2)
            .otherwise(pl.col("cumulative_mw"))
            .alias("cumulative_mw"),
            pl.when(fut)
            .then(pl.col("price_hi") + 500)
            .otherwise(pl.col("price_hi"))
            .alias("price_hi"),
        ),
        view.caps,
    )


def audit_leakage(
    make_model: Callable[[], Model],
    view: DataView,
    market: str,
    horizon: str,
    issues: list[datetime],
    train_days: int = 60,
    feature_fn: FeatureFn = features.build,
) -> int:
    """Re-issue forecasts with all later data altered; any difference is a leak.

    For each audited issue the whole pipeline (features, training frame, fit,
    predict) is run on the real view and on a view corrupted after the issue time.
    Returns the number of issues audited (those with a forecast). Raises LeakageError
    on a difference, or if no sampled issue had a forecast to compare.
    """
    audited = 0
    for issue in issues:
        day = issue.astimezone(IST).date()
        clean = run(make_model(), view, market, horizon, day, day, train_days, feature_fn)
        if clean.forecasts.is_empty():
            continue  # the model issued nothing here (not enough history): nothing to compare
        dirty = run(
            make_model(),
            corrupt_after(view, issue),
            market,
            horizon,
            day,
            day,
            train_days,
            feature_fn,
        )
        cols = [*KEY, "q10", "q50", "q90"]
        if dirty.forecasts.is_empty() or not clean.forecasts.select(cols).equals(
            dirty.forecasts.select(cols)
        ):
            raise LeakageError(
                f"{market} {horizon} forecast issued {issue.isoformat()} depends on data "
                "that was not available at that time"
            )
        audited += 1
    if issues and audited == 0:
        raise LeakageError(f"{market} {horizon}: no sampled issue produced a forecast to audit")
    return audited
