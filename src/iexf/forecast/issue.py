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
from datetime import datetime, timedelta
from pathlib import Path

import polars as pl
import psycopg

from iexf import features
from iexf.backtest import harness
from iexf.features import DataView
from iexf.ingest.iex import IST
from iexf.models.baseline import SeasonalNaive
from iexf.models.common import feature_columns
from iexf.models.ensemble import Ensemble
from iexf.models.lgbm import LgbmQuantile, LgbmSpread
from iexf.models.linear import Lear
from iexf.registry import registry

KEY = ["delivery_date", "block"]
QUANTILES = {"q10": 0.1, "q50": 0.5, "q90": 0.9}
WEATHER_CHECK = "temp_load_fc"  # a forecast input whose absence marks the issue degraded
WEATHER_MIN_SHARE = 0.5  # of target blocks that must have it


def make_model(family: str, market: str, horizon: str) -> harness.Model:
    if family == "seasonal_naive":
        return SeasonalNaive(market, horizon)
    if family == "lgbm":
        return LgbmQuantile(market, horizon)
    if family == "lear":
        return Lear(market, horizon)
    if family == "lgbm_spread":
        return LgbmSpread(market, horizon)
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
    model_dir: Path,
    train_days: int = 365,
) -> str:
    """Fit `family` on outcomes public at `issue_time`; returns the model version id."""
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
    model_dir.mkdir(parents=True, exist_ok=True)
    path = model_dir / f"{version_id}.pkl"
    path.write_bytes(blob)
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
        artifact_path=path.name,
    )
    return version_id


def _load(
    conn: psycopg.Connection,
    market: str,
    horizon: str,
    family: str,
    issue_time: datetime,
    model_dir: Path,
) -> tuple[str, harness.Model] | None:
    found = registry.latest_version(conn, market, horizon, family, issue_time)
    if found is None:
        return None
    version_id, artifact = found
    return version_id, pickle.loads((model_dir / artifact).read_bytes())  # noqa: S301


def issue(
    conn: psycopg.Connection,
    view: DataView,
    market: str,
    horizon: str,
    issue_time: datetime,
    model_dir: Path,
    snapshot_dir: Path | None = None,
) -> dict:
    """Append one forecast issue to `forecast`. Returns what was issued and why degraded."""
    feats = harness.with_cap(features.build(view, issue_time, horizon, market), view.caps, market)
    snapshot = features.snapshot_id(feats)
    if snapshot_dir is not None:
        features.save_snapshot(feats, horizon, market, snapshot_dir)
    reasons: list[str] = []
    if feats[WEATHER_CHECK].null_count() > feats.height * (1 - WEATHER_MIN_SHARE):
        reasons.append("weather forecast missing for most target blocks")
    champ = registry.champion(conn, market, horizon)
    family = champ["family"] if champ else registry.BASELINE
    if champ is None:
        reasons.append("no champion promoted; baseline issued")
    parts: list[pl.DataFrame] = []
    remaining = feats
    for fam in dict.fromkeys([family, registry.BASELINE]):
        loaded = _load(conn, market, horizon, fam, issue_time, model_dir)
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
    bounded = harness.bound(issued, view.caps, market)
    degraded = bool(reasons)
    rows = [
        (
            issue_time,
            market,
            r["delivery_date"],
            r["block"],
            horizon,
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
            "INSERT INTO forecast (issue_time, market, delivery_date, block, horizon, quantile, "
            " value, model_version, data_snapshot_id, degraded_flag) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            rows,
        )
    return {
        "rows": len(rows),
        "blocks": bounded.height,
        "missing": remaining.height,
        "degraded": degraded or bool(bounded["fallback"].any()),
        "reasons": reasons,
        "snapshot": snapshot,
        "family": family,
    }
