"""Model versions and champions. Promotion follows invariant 6.

A model family becomes champion for a market and horizon only if its backtest
beats both the seasonal-naive baseline and the current champion on the primary
metric (relative MAE against the seasonal naive, over the whole window), using
runs over the same issues. Every promotion is a new row; nothing is overwritten.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime

import psycopg

PRIMARY = "rmae"
BASELINE = "seasonal_naive"


class PromotionRefused(ValueError):
    """The candidate does not meet the promotion rule."""


@dataclass(frozen=True)
class Run:
    run_id: str
    model: str
    first_issue: datetime
    last_issue: datetime
    issues: int
    rmae: float
    mae: float
    skipped: int | None = None  # scheduled issues with no forecast; None before it was kept


def latest_run(conn: psycopg.Connection, market: str, horizon: str, model: str) -> Run | None:
    row = conn.execute(
        "SELECT r.run_id, r.model, r.first_issue, r.last_issue, r.issues, "
        " max(m.value) FILTER (WHERE m.metric = 'rmae'), "
        " max(m.value) FILTER (WHERE m.metric = 'mae'), r.skipped "
        "FROM backtest_run r JOIN backtest_metric m USING (run_id) "
        "WHERE r.market = %s AND r.horizon = %s AND r.model = %s "
        " AND m.lead = 'all' AND m.block_group = 'all' "
        "GROUP BY r.run_id ORDER BY r.created_at DESC LIMIT 1",
        (market, horizon, model),
    ).fetchone()
    return Run(*row) if row else None


def champion(
    conn: psycopg.Connection,
    market: str,
    horizon: str,
    area: str = "MKT",
    as_of: datetime | None = None,
) -> dict | None:
    """The champion now, or the one in force at `as_of` (promoted at or before it)."""
    row = conn.execute(
        "SELECT family, backtest_run_id, value, baseline_value, reason, promoted_at "
        "FROM champion WHERE market = %s AND horizon = %s AND area = %s "
        " AND (%s::timestamptz IS NULL OR promoted_at <= %s::timestamptz) "
        "ORDER BY id DESC LIMIT 1",
        (market, horizon, area, as_of, as_of),
    ).fetchone()
    if row is None:
        return None
    keys = ("family", "backtest_run_id", "value", "baseline_value", "reason", "promoted_at")
    return dict(zip(keys, row, strict=True))


def promote(conn: psycopg.Connection, market: str, horizon: str, family: str) -> dict:
    """Make `family` champion if its latest backtest earns it. Raises PromotionRefused."""
    base = latest_run(conn, market, horizon, BASELINE)
    cand = latest_run(conn, market, horizon, family)
    if base is None:
        raise PromotionRefused(f"no baseline backtest for {market} {horizon}")
    if cand is None:
        raise PromotionRefused(f"no backtest of {family} for {market} {horizon}")
    if (cand.first_issue, cand.last_issue) != (base.first_issue, base.last_issue):
        raise PromotionRefused(
            f"{family} and the baseline were not backtested over the same issues"
        )
    for run in (base, cand):
        if run.skipped:
            raise PromotionRefused(
                f"the {run.model} backtest has {run.skipped} scheduled issues with no forecast; "
                "fix the data gap and backtest again"
            )
    if cand.issues != base.issues:
        raise PromotionRefused(
            f"{family} forecast {cand.issues} of the baseline's {base.issues} issues: "
            "not the same issues"
        )
    current = champion(conn, market, horizon)
    if family != BASELINE:
        if not cand.rmae < 1.0:
            raise PromotionRefused(
                f"{family} does not beat the seasonal naive: relative MAE {cand.rmae:.3f}"
            )
        if current and current["family"] != family:
            # Judge against the champion's newest backtest over the same issues when there
            # is one; its score at promotion time is from an older window.
            fresh = latest_run(conn, market, horizon, current["family"])
            same = fresh is not None and (
                fresh.first_issue,
                fresh.last_issue,
                fresh.issues,
            ) == (cand.first_issue, cand.last_issue, cand.issues)
            bar = fresh.rmae if fresh is not None and same else current["value"]
            if not cand.rmae < bar:
                raise PromotionRefused(
                    f"{family} ({cand.rmae:.3f}) does not beat the champion "
                    f"{current['family']} ({bar:.3f})"
                )
    elif current is not None:
        raise PromotionRefused("the baseline is only the champion when there is no other")
    reason = (
        f"relative MAE {cand.rmae:.3f} over {cand.issues} issues "
        f"{cand.first_issue:%Y-%m-%d} to {cand.last_issue:%Y-%m-%d}"
        + (f"; previous champion {current['family']} {current['value']:.3f}" if current else "")
    )
    conn.execute(
        "INSERT INTO champion (market, horizon, family, backtest_run_id, baseline_run_id, "
        " primary_metric, value, baseline_value, reason) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (market, horizon, family, cand.run_id, base.run_id, PRIMARY, cand.rmae, 1.0, reason),
    )
    return {"family": family, "reason": reason}


def demote_if_beaten(conn: psycopg.Connection, market: str, horizon: str) -> dict | None:
    """Hand the issue back to the baseline when the champion's newest backtest, over the
    same issues as the newest baseline backtest, no longer beats it. Appends a row."""
    current = champion(conn, market, horizon)
    if current is None or current["family"] == BASELINE:
        return None
    base = latest_run(conn, market, horizon, BASELINE)
    fresh = latest_run(conn, market, horizon, current["family"])
    if base is None or fresh is None:
        return None
    if (fresh.first_issue, fresh.last_issue) != (base.first_issue, base.last_issue):
        return None
    if fresh.rmae < 1.0:
        return None
    reason = (
        f"demoted: {current['family']} relative MAE {fresh.rmae:.3f} over {fresh.issues} issues "
        f"{fresh.first_issue:%Y-%m-%d} to {fresh.last_issue:%Y-%m-%d} no longer beats the baseline"
    )
    conn.execute(
        "INSERT INTO champion (market, horizon, family, backtest_run_id, baseline_run_id, "
        " primary_metric, value, baseline_value, reason) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (market, horizon, BASELINE, base.run_id, base.run_id, PRIMARY, 1.0, 1.0, reason),
    )
    return {"family": BASELINE, "reason": reason}


def revert(conn: psycopg.Connection, market: str, horizon: str, why: str) -> dict:
    """Undo the last promotion by re-recording the champion before it."""
    rows = conn.execute(
        "SELECT family, backtest_run_id, baseline_run_id, primary_metric, value, baseline_value "
        "FROM champion WHERE market = %s AND horizon = %s AND area = 'MKT' "
        "ORDER BY id DESC LIMIT 2",
        (market, horizon),
    ).fetchall()
    if len(rows) < 2:
        raise PromotionRefused(f"{market} {horizon} has no earlier champion to revert to")
    family, run_id, base_id, metric, value, base_value = rows[1]
    conn.execute(
        "INSERT INTO champion (market, horizon, family, backtest_run_id, baseline_run_id, "
        " primary_metric, value, baseline_value, reason) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (market, horizon, family, run_id, base_id, metric, value, base_value, f"revert: {why}"),
    )
    return {"family": family, "reason": f"revert: {why}"}


def register_version(
    conn: psycopg.Connection,
    *,
    version_id: str,
    market: str,
    horizon: str,
    family: str,
    trained_at: datetime,
    train_from: date | None,
    train_to: date | None,
    train_rows: int,
    feature_set_hash: str,
    code_commit: str | None,
    metrics: dict,
    artifact_path: str,
) -> None:
    conn.execute(
        "INSERT INTO model_version (id, market, horizon, family, trained_at, train_from, "
        " train_to, train_rows, feature_set_hash, code_commit, metrics, artifact_path) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (id) DO NOTHING",
        (
            version_id,
            market,
            horizon,
            family,
            trained_at,
            train_from,
            train_to,
            train_rows,
            feature_set_hash,
            code_commit,
            json.dumps(metrics),
            artifact_path,
        ),
    )


def latest_version(
    conn: psycopg.Connection, market: str, horizon: str, family: str, not_after: datetime
) -> tuple[str, str] | None:
    """(id, artifact path) of the newest version fitted at or before `not_after`."""
    row = conn.execute(
        "SELECT id, artifact_path FROM model_version WHERE market = %s AND horizon = %s "
        " AND family = %s AND trained_at <= %s ORDER BY trained_at DESC, created_at DESC LIMIT 1",
        (market, horizon, family, not_after),
    ).fetchone()
    return (row[0], row[1]) if row else None
