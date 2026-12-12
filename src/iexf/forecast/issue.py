"""Train a model version and issue a forecast.

`train` fits a model family on the feature rows of the issues before an issue time,
exactly as the backtest does, stores it and registers the version. `issue` builds
the features for an issue time, predicts with the champion's newest version, bounds
the result and appends it to `forecast`. Where the champion cannot forecast a block
the seasonal-naive baseline is issued for it with the degraded flag set; a block
neither can forecast is not issued, and is counted in the result.
"""

from __future__ import annotations

import hashlib
import pickle
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

import polars as pl
import psycopg

from iexf import features
from iexf.backtest import harness
from iexf.features import DataView
from iexf.forecast import scenario as scen
from iexf.ingest.iex import IST
from iexf.models.baseline import SeasonalNaive
from iexf.models.common import feature_columns
from iexf.models.ensemble import Ensemble
from iexf.models.lgbm import LgbmQuantile, LgbmSpread
from iexf.models.linear import Lear
from iexf.models.long_horizon import LgbmLong, RidgeLong
from iexf.models.seasonal_curve import SeasonalCurve
from iexf.registry import registry

KEY = ["delivery_date", "block"]
QUANTILES = {"q10": 0.1, "q50": 0.5, "q90": 0.9}
WEATHER_CHECK = "temp_load_fc"  # a forecast input whose absence marks the issue degraded
WEATHER_MIN_SHARE = 0.5  # of target blocks that must have it
LONG = ("month_ahead", "year_ahead")
DEFAULT_TRAIN_DAYS = 365
TRAIN_DAYS = {"month_ahead": 730, "year_ahead": 730}  # issues a model is fitted on
JOIN_DAYS = (6, 8)  # lead days on which the week-ahead and the curve are compared
JOIN_FADE = 7.0  # days over which the week-ahead's level correction fades
ROOT = Path(__file__).resolve().parents[3]


def make_model(family: str, market: str, horizon: str) -> harness.Model:
    if family == "seasonal_naive":
        return SeasonalNaive(market, horizon)
    if family == "lgbm":
        return LgbmQuantile(market, horizon)
    if family == "lear":
        return Lear(market, horizon)
    if family == "lgbm_spread":
        return LgbmSpread(market, horizon)
    if family == "seasonal_curve":
        return SeasonalCurve(market, horizon)
    if family == "lgbm_long":
        return LgbmLong(market, horizon)
    if family == "ridge_long":
        return RidgeLong(market, horizon)
    if family == "long_ensemble":
        return Ensemble(
            [SeasonalCurve(market, horizon), LgbmLong(market, horizon), RidgeLong(market, horizon)],
            name="long_ensemble",
        )
    if family == "ensemble":
        return Ensemble([LgbmQuantile(market, horizon), Lear(market, horizon)])
    raise ValueError(f"unknown model family {family}")


def _commit() -> str | None:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True
        )
        return out.stdout.strip() or None
    except OSError:
        return None


def train(
    conn: psycopg.Connection,
    view: DataView,
    market: str,
    horizon: str,
    family: str,
    issue_time: datetime,
    train_days: int | None = None,
) -> str:
    """Fit `family` on outcomes public at `issue_time`; returns the model version id."""
    train_days = train_days or TRAIN_DAYS.get(horizon, DEFAULT_TRAIN_DAYS)
    day = issue_time.astimezone(IST).date()
    frames = []
    for t in harness.issue_times(horizon, day - timedelta(days=train_days), day):
        if t >= issue_time:
            continue
        try:
            frames.append(
                harness.with_cap(features.build(view, t, horizon, market), view.caps, market)
            )
        except ValueError:
            continue
    frame = harness.training_frame(frames, view, market, issue_time)
    model = make_model(family, market, horizon)
    model.fit(frame)
    columns = feature_columns(frame) if frame.height else []
    feature_hash = hashlib.sha256("|".join(columns).encode()).hexdigest()[:16]
    blob = pickle.dumps(model)
    digest = hashlib.sha256(blob).hexdigest()[:8]
    version_id = f"{market}-{horizon}-{family}-{issue_time.astimezone(IST):%Y%m%dT%H%M}-{digest}"
    metrics: dict = {}
    importance = getattr(model, "importance", None)
    if importance is not None and frame.height:
        top = importance().head(15)
        metrics["gain_share"] = dict(zip(top["feature"], top["gain_share"], strict=True))
    registry.register_version(
        conn,
        version_id=version_id,
        market=market,
        horizon=horizon,
        family=family,
        trained_at=issue_time,
        train_from=frame["delivery_date"].min() if frame.height else None,  # type: ignore[arg-type]
        train_to=frame["delivery_date"].max() if frame.height else None,  # type: ignore[arg-type]
        train_rows=frame.height,
        feature_set_hash=feature_hash,
        code_commit=_commit(),
        metrics=metrics,
        artifact_path="db:model_artifact",
    )
    conn.execute(
        "INSERT INTO model_artifact VALUES (%s, %s, %s) ON CONFLICT (version_id) DO NOTHING",
        (version_id, blob, hashlib.sha256(blob).hexdigest()),
    )
    return version_id


def _load(
    conn: psycopg.Connection, market: str, horizon: str, family: str, issue_time: datetime
) -> tuple[str, harness.Model] | None:
    """The newest version of `family` fitted at or before the issue time, from the database.

    The bytes are the project's own pickles, written only by `train` and checked
    against their stored digest before loading.
    """
    found = registry.latest_version(conn, market, horizon, family, issue_time)
    if found is None:
        return None
    row = conn.execute(
        "SELECT body, sha256 FROM model_artifact WHERE version_id = %s", (found[0],)
    ).fetchone()
    if row is None:
        return None
    body = bytes(row[0])
    if hashlib.sha256(body).hexdigest() != row[1]:
        raise ValueError(f"model artifact {found[0]} does not match its digest")
    return found[0], pickle.loads(body)  # noqa: S301


def _latest_week_ahead(conn: psycopg.Connection, market: str, issue_time: datetime) -> pl.DataFrame:
    """The newest week-ahead issue of the same day at or before `issue_time` (base, wide)."""
    rows = conn.execute(
        "SELECT delivery_date, block, quantile::float8, value::float8 FROM forecast "
        "WHERE market = %s AND area = 'MKT' AND horizon = 'week_ahead' AND scenario = 'base' "
        " AND issue_time = (SELECT max(issue_time) FROM forecast WHERE market = %s "
        "   AND horizon = 'week_ahead' AND issue_time <= %s AND issue_time > %s)",
        (market, market, issue_time, issue_time - timedelta(hours=24)),
    ).fetchall()
    if not rows:
        return pl.DataFrame()
    long = pl.DataFrame(
        rows,
        schema={
            "delivery_date": pl.Date(),
            "block": pl.Int32(),
            "quantile": pl.Float64(),
            "value": pl.Float64(),
        },
        orient="row",
    )
    return long.pivot("quantile", index=KEY, values="value").rename(
        {"0.1": "w10", "0.5": "w50", "0.9": "w90"}
    )


def blend_with_week(curve: pl.DataFrame, week: pl.DataFrame) -> pl.DataFrame:
    """Make the seasonal curve agree with the week-ahead forecast where they meet.

    `curve` has lead_day, q10, q50, q90; `week` has w10, w50, w90 for lead days 2 to 8.
    Days the week-ahead covers take its values. The ratio of the two medians over the
    last days they share (JOIN_DAYS) is the level correction; it is applied in full on
    the next day and fades with exp(-(lead - 8) / JOIN_FADE), so the curve joins the
    week-ahead without a step and returns to its seasonal level.
    """
    j = curve.join(week, on=KEY, how="left")
    overlap = j.filter(pl.col("lead_day").is_between(*JOIN_DAYS) & pl.col("w50").is_not_null())
    if overlap.is_empty() or overlap["q50"].sum() <= 0:
        return curve
    ratio = float(overlap["w50"].sum()) / float(overlap["q50"].sum())
    last = int(overlap["lead_day"].max())  # type: ignore[arg-type]
    fade = 1 + (ratio - 1) * (-(pl.col("lead_day") - last).clip(lower_bound=0) / JOIN_FADE).exp()
    return j.with_columns(
        pl.when(pl.col(w).is_not_null()).then(pl.col(w)).otherwise(pl.col(q) * fade).alias(q)
        for q, w in (("q10", "w10"), ("q50", "w50"), ("q90", "w90"))
    ).drop("w10", "w50", "w90")


def issue(
    conn: psycopg.Connection,
    view: DataView,
    market: str,
    horizon: str,
    issue_time: datetime,
    snapshot_dir: Path | None = None,
) -> dict:
    """Append one forecast issue to `forecast`. Returns what was issued and why degraded."""
    feats = harness.with_cap(features.build(view, issue_time, horizon, market), view.caps, market)
    snapshot = features.snapshot_id(feats)
    if snapshot_dir is not None:
        features.save_snapshot(feats, horizon, market, snapshot_dir)
    reasons: list[str] = []
    if WEATHER_CHECK in feats.columns and feats[WEATHER_CHECK].null_count() > feats.height * (
        1 - WEATHER_MIN_SHARE
    ):
        reasons.append("weather forecast missing for most target blocks")
    champ = registry.champion(conn, market, horizon)
    family = champ["family"] if champ else registry.BASELINE
    if champ is None:
        reasons.append("no champion promoted; baseline issued")
    parts: list[pl.DataFrame] = []
    remaining = feats
    for fam in dict.fromkeys([family, registry.BASELINE]):
        loaded = _load(conn, market, horizon, fam, issue_time)
        if loaded is None:
            reasons.append(f"no trained {fam} version")
            continue
        version_id, model = loaded
        pred = model.predict(remaining).filter(pl.col("q50").is_not_null())
        fallback = fam != family
        if fallback and pred.height:
            reasons.append(f"{pred.height} blocks issued from the baseline")
        parts.append(
            pred.select(*KEY, "q10", "q50", "q90").with_columns(
                pl.lit(version_id).alias("model_version"), pl.lit(fallback).alias("fallback")
            )
        )
        remaining = remaining.join(pred.select(KEY), on=KEY, how="anti")
        if remaining.is_empty():
            break
    issued = pl.concat(parts) if parts else pl.DataFrame()
    if issued.is_empty():
        return {
            "rows": 0,
            "blocks": 0,
            "missing": feats.height,
            "degraded": True,
            "reasons": reasons,
            "snapshot": snapshot,
            "family": family,
        }
    bounded = harness.bound(issued, view.caps, market).with_columns(
        pl.lit("base").alias("scenario")
    )
    effect = None
    if horizon in LONG:
        lead = feats.select(*KEY, "lead_day")
        week = _latest_week_ahead(conn, market, issue_time)
        if week.is_empty():
            reasons.append("no week-ahead issue to join the curve to")
        else:
            bounded = blend_with_week(bounded.join(lead, on=KEY), week).drop("lead_day")
        scenarios, min_blocks = scen.load(ROOT / "config/scenarios.yaml")
        at = issue_time.astimezone(UTC)
        effect = scen.effects(
            view.curves.filter(pl.col("available_at") <= at),
            view.prices.filter(pl.col("available_at") <= at),
            market,
            scenarios,
            min_blocks,
        )
        extra = ["model_version", "fallback"]
        bounded = harness.bound(
            scen.apply(bounded.drop("cap", "scenario"), effect), view.caps, market
        ).select(*KEY, "q10", "q50", "q90", *extra, "scenario")
    degraded = bool(reasons)
    rows = [
        (
            issue_time,
            market,
            r["delivery_date"],
            r["block"],
            horizon,
            r["scenario"],
            level,
            round(r[q], 2),
            r["model_version"],
            snapshot,
            degraded or r["fallback"],
        )
        for r in bounded.iter_rows(named=True)
        for q, level in QUANTILES.items()
    ]
    with conn.transaction(), conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO forecast (issue_time, market, delivery_date, block, horizon, scenario, "
            " quantile, value, model_version, data_snapshot_id, degraded_flag) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            rows,
        )
        if effect is not None and effect.height:
            cur.executemany(
                "INSERT INTO scenario_effect VALUES (%s,%s,%s,%s,%s,%s,%s,%s) "
                "ON CONFLICT DO NOTHING",
                [(issue_time, market, *r) for r in effect.iter_rows()],
            )
    base_blocks = bounded.filter(pl.col("scenario") == "base").height
    return {
        "rows": len(rows),
        "blocks": base_blocks,
        "scenarios": sorted(bounded["scenario"].unique().to_list()),
        "missing": remaining.height,
        "degraded": degraded or bool(bounded["fallback"].any()),
        "reasons": reasons,
        "snapshot": snapshot,
        "family": family,
    }
