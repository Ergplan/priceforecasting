"""The scheduled jobs: the daily issue and the 15-day cycle. Both are idempotent.

`daily` refreshes data, makes sure a trained model exists, and issues day-ahead and
week-ahead for today's scheduled issue time unless that issue already exists. A
scheduled issue that can no longer be made honestly (the results it would forecast
are already published) is not back-filled; it is recorded as missed and alerted.
`cycle` does the same for all four horizons after retraining, and writes the cycle
report.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path

import psycopg

from iexf import features
from iexf.backtest import harness
from iexf.features import DataView
from iexf.forecast import issue as fc
from iexf.ingest.iex import IST
from iexf.monitor import alert, status
from iexf.registry import registry

ROOT = Path(__file__).resolve().parents[3]
SHORT = ("day_ahead", "week_ahead")
LONG = ("month_ahead", "year_ahead")
MARKETS = ("DAM", "GDAM")
CATCH_UP_DAYS = 3  # scheduled daily issues this far back are made if they are missing
LATE_HOURS = 2.0
Loader = Callable[[psycopg.Connection], DataView]


def scheduled_issue(now: datetime) -> datetime:
    """Today's scheduled issue time (IST)."""
    return now.astimezone(IST).replace(
        hour=harness.schedule_spec()["issue_hour"], minute=0, second=0, microsecond=0
    )


def has_issue(conn: psycopg.Connection, market: str, horizon: str, when: datetime) -> bool:
    row = conn.execute(
        "SELECT 1 FROM forecast WHERE market = %s AND horizon = %s AND issue_time = %s LIMIT 1",
        (market, horizon, when),
    ).fetchone()
    return row is not None


def ensure_models(
    conn: psycopg.Connection,
    view: DataView,
    market: str,
    horizon: str,
    when: datetime,
    force: bool = False,
) -> list[str]:
    """Train the baseline and the champion family if their newest version is too old."""
    max_age = timedelta(days=status.spec()["max_model_age_days"])
    champ = registry.champion(conn, market, horizon, as_of=when)
    trained = []
    families: list[str] = [registry.BASELINE]
    if champ and champ["family"] != registry.BASELINE:
        families.append(str(champ["family"]))
    for family in families:
        row = conn.execute(
            "SELECT max(trained_at) FROM model_version "
            "WHERE market = %s AND horizon = %s AND family = %s AND trained_at <= %s",
            (market, horizon, family, when),
        ).fetchone()
        newest = row[0] if row else None
        if force or newest is None or when - newest > max_age:
            trained.append(fc.train(conn, view, market, horizon, family, when))
    return trained


FIRST_LEAD = {"day_ahead": 1, "week_ahead": 2}


def outcome_published(conn: psycopg.Connection, market: str, horizon: str, when: datetime) -> bool:
    """Whether the first delivery day a short-horizon issue would forecast already has
    published prices. Such an issue can no longer be made as a forecast; it is recorded
    as missed, not back-filled. Long horizons are issued late: at most the first days of
    hundreds are known, and scoring only counts rows written before their outcome."""
    if horizon not in FIRST_LEAD:
        return False
    first = when.astimezone(IST).date() + timedelta(days=FIRST_LEAD[horizon])
    row = conn.execute(
        "SELECT 1 FROM price_actual WHERE market = %s AND area = 'ALL' AND delivery_date = %s "
        "LIMIT 1",
        (market, first),
    ).fetchone()
    return row is not None


def issue_all(
    conn: psycopg.Connection,
    view: DataView,
    horizons: tuple[str, ...],
    when: datetime,
    retrain: bool = False,
    snapshot_dir: Path | None = None,
    now: datetime | None = None,
) -> list[dict]:
    """Issue each market and horizon for `when` unless it is already issued.

    An issue made well after its scheduled time is still built only from data that
    was available at that time; it is marked late in the result.
    """
    out = []
    late = round(((now or when) - when).total_seconds() / 3600, 1)
    for horizon in horizons:
        for market in MARKETS:
            item: dict = {"market": market, "horizon": horizon, "issue_time": when.isoformat()}
            if late >= LATE_HOURS:
                item["late_hours"] = late
            if has_issue(conn, market, horizon, when):
                out.append({**item, "status": "already issued"})
                continue
            try:
                if outcome_published(conn, market, horizon, when):
                    raise ValueError("the results of the first target day are already published")
                item["trained"] = ensure_models(conn, view, market, horizon, when, retrain)
                res = fc.issue(conn, view, market, horizon, when, snapshot_dir)
            except Exception as exc:  # one failed issue must not stop the others
                out.append({**item, "status": "missed", "why": alert.redact(str(exc))})
                alert.raise_alert(
                    conn,
                    "missed_issue",
                    f"{market} {horizon} not issued for {when:%Y-%m-%d}",
                    str(exc),
                )
                continue
            state = "issued" if res["rows"] else "missed"
            out.append({**item, "status": state, **res})
            if res["degraded"]:
                alert.raise_alert(
                    conn,
                    "degraded",
                    f"{market} {horizon} issued degraded",
                    "; ".join(res["reasons"]) or "no forecast could be made",
                )
    return out


def check_and_alert(conn: psycopg.Connection, now: datetime) -> list[status.Check]:
    checks = status.all_checks(conn, now)
    for c in checks:
        if not c.ok:
            alert.raise_alert(conn, c.kind, f"{c.name}: {c.kind.replace('_', ' ')}", c.detail)
    return checks


def record(conn: psycopg.Connection, job: str, started: datetime, ok: bool, summary: dict) -> None:
    import json

    conn.execute(
        "INSERT INTO job_run (job, started_at, ok, summary) VALUES (%s, %s, %s, %s)",
        (job, started, ok, json.dumps(summary, default=str)),
    )


def safe_refresh(
    conn: psycopg.Connection, refresh: Callable[[psycopg.Connection], None] | None
) -> str | None:
    """Run the data refresh. A source that fails is recorded as an alert and the job goes
    on: the forecast is still issued from what is in the store, and the freshness checks
    and the degraded flag say what was missing."""
    if refresh is None:
        return None
    try:
        refresh(conn)
    except Exception as exc:
        alert.raise_alert(conn, "stale_data", "data refresh failed", str(exc))
        return alert.redact(str(exc))
    return None


def daily(
    conn: psycopg.Connection,
    now: datetime,
    load_view: Loader,
    refresh: Callable[[psycopg.Connection], None] | None = None,
) -> dict:
    """Refresh data, then issue day-ahead and week-ahead for today's scheduled time and
    for any scheduled time in the last CATCH_UP_DAYS days that has no issue."""
    refresh_error = safe_refresh(conn, refresh)
    view = load_view(conn)
    issues = []
    for back in range(CATCH_UP_DAYS, -1, -1):
        when = scheduled_issue(now) - timedelta(days=back)
        if when <= now:
            issues += issue_all(
                conn, view, SHORT, when, snapshot_dir=ROOT / "data/snapshots", now=now
            )
    checks = check_and_alert(conn, now)
    ok = all(i["status"] != "missed" for i in issues)
    summary = {
        "issues": issues,
        "failed_checks": [c.name for c in checks if not c.ok],
        "refresh_error": refresh_error,
    }
    record(conn, "daily", now, ok, summary)
    return summary


def cycle(
    conn: psycopg.Connection,
    now: datetime,
    load_view: Loader,
    refresh: Callable[[psycopg.Connection], None] | None = None,
    rebacktest: Callable[[psycopg.Connection, DataView], list[str]] | None = None,
    report_dir: Path | None = None,
) -> dict:
    """The 15-day cycle: refresh, backtest and promote, retrain, issue all horizons, report."""
    refresh_error = safe_refresh(conn, refresh)
    view = load_view(conn)
    promotions = rebacktest(conn, view) if rebacktest is not None else []
    when = scheduled_issue(now)
    if when > now:
        raise ValueError("the cycle runs at or after the scheduled issue time")
    issues = issue_all(
        conn,
        view,
        (*SHORT, *LONG),
        when,
        retrain=True,
        snapshot_dir=ROOT / "data/snapshots",
        now=now,
    )
    checks = check_and_alert(conn, now)
    summary = {
        "issues": issues,
        "promotions": promotions,
        "failed_checks": [c.name for c in checks if not c.ok],
        "refresh_error": refresh_error,
    }
    ok = all(i["status"] != "missed" for i in issues)
    record(conn, "cycle", now, ok, summary)
    if report_dir is not None:
        summary["report"] = str(write_report(conn, now, summary, checks, report_dir))
    return summary


def write_report(
    conn: psycopg.Connection,
    now: datetime,
    summary: dict,
    checks: list[status.Check],
    report_dir: Path,
) -> Path:
    day = now.astimezone(IST).date()
    lines = [
        f"# Cycle report {day}",
        "",
        f"Run at {now.astimezone(IST):%Y-%m-%d %H:%M} IST.",
        "",
        *(
            [f"**Data refresh failed:** {summary['refresh_error']}", ""]
            if summary.get("refresh_error")
            else []
        ),
        "## Issues",
        "",
        "| market | horizon | status | model | blocks | degraded | note |",
        "|---|---|---|---|---|---|---|",
    ]
    for i in summary["issues"]:
        note = "; ".join(i.get("reasons", [])) or i.get("why", "")
        lines.append(
            f"| {i['market']} | {i['horizon']} | {i['status']} | {i.get('family', '')} | "
            f"{i.get('blocks', '')} | {i.get('degraded', '')} | {note} |"
        )
    lines += [
        "",
        "## Champions",
        "",
        "| market | horizon | family | relative MAE | since |",
        "|---|---|---|---|---|",
    ]
    for horizon in (*SHORT, *LONG):
        for market in MARKETS:
            c = registry.champion(conn, market, horizon)
            lines.append(
                f"| {market} | {horizon} | {c['family']} | {c['value']:.3f} | "
                f"{c['promoted_at']:%Y-%m-%d} |"
                if c
                else f"| {market} | {horizon} | none (baseline issued) | | |"
            )
    if summary.get("promotions"):
        lines += ["", "## Promotion decisions this cycle", ""] + [
            f"- {p}" for p in summary["promotions"]
        ]
    lines += [
        "",
        "## Issued forecasts against outcomes, trailing window",
        "",
        "| market | horizon | blocks | MAE | naive MAE | relative MAE | degraded share |",
        "|---|---|---|---|---|---|---|",
    ]
    for t in status.tracking(conn, now):
        rmae = f"{t['rmae']:.3f}" if t["rmae"] is not None else ""
        lines.append(
            f"| {t['market']} | {t['horizon']} | {t['blocks']} | {t['mae']:,.0f} | "
            f"{t['naive_mae']:,.0f} | {rmae} | {t['degraded_share']:.0%} |"
        )
    lines += ["", "## Checks", "", "| check | ok | detail |", "|---|---|---|"]
    lines += [f"| {c.name} | {'yes' if c.ok else 'NO'} | {c.detail} |" for c in checks]
    report_dir.mkdir(parents=True, exist_ok=True)
    path = report_dir / f"{day}.md"
    path.write_text("\n".join(lines) + "\n")
    return path


def default_view(conn: psycopg.Connection) -> DataView:
    return features.DataView.load(conn, ROOT / "config/weather_points.yaml")
