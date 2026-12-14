"""Single entry point for every job: iexf <command>."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from iexf.monitor import watch

ROOT = Path(__file__).resolve().parents[2]
NOT_BUILT: dict[str, int] = {}
PRICE_MARKETS = ("DAM", "GDAM", "RTM")
CURVE_MARKETS = ("DAM", "GDAM")


def _ingest(args: argparse.Namespace) -> int:
    from iexf.ingest import iex, iex_curves
    from iexf.store import db

    today = datetime.now(iex.IST).date()
    end = args.to or today + timedelta(days=1)
    with db.connect() as conn:
        db.migrate(conn)
        if args.what == "weather":
            from iexf.ingest import weather

            start = args.since or iex.FIRST_15_MIN_DATE - timedelta(days=31)
            weather.ingest_weather(
                conn, ROOT / "config/weather_points.yaml", start, args.to or today
            )
        elif args.what == "prices":
            start = args.since or iex.FIRST_15_MIN_DATE
            for market in args.market or PRICE_MARKETS:
                iex.ingest_prices(conn, market, start, end)
        else:
            start = args.since or end - timedelta(days=2)
            if args.market and "RTM" in args.market:
                print("RTM has no day-ahead clearing curve", file=sys.stderr)
                return 2
            for market in args.market or CURVE_MARKETS:
                iex_curves.ingest_curves(conn, market, start, end, args.budget)
    return 0


def _features(args: argparse.Namespace) -> int:
    from iexf import features
    from iexf.ingest.iex import IST
    from iexf.store import db

    issue = args.issue or datetime.now(IST)
    if issue.tzinfo is None:
        issue = issue.replace(tzinfo=IST)
    with db.connect() as conn:
        view = features.DataView.load(conn, ROOT / "config/weather_points.yaml")
    for market in args.market or ("DAM", "GDAM"):
        for horizon in args.horizon or ("day_ahead", "week_ahead", "month_ahead", "year_ahead"):
            frame = features.build(view, issue, horizon, market)
            path = features.save_snapshot(frame, horizon, market, ROOT / "data/snapshots")
            nulls = sum(frame[c].null_count() for c in frame.columns)
            share = nulls / (frame.height * frame.width)
            print(
                f"{market} {horizon}: {frame.height} rows x {frame.width} columns,"
                f" {share:.1%} null, snapshot {path.name}"
            )
    return 0


def _models(market: str, horizon: str, names: list[str] | None) -> list:
    """The model set for a market and horizon: the baseline always runs (invariant 6)."""
    from iexf.models.baseline import SeasonalNaive
    from iexf.models.lgbm import LgbmQuantile, LgbmSpread
    from iexf.models.linear import Lear

    out: list = [SeasonalNaive(market, horizon)]
    if horizon in ("day_ahead", "week_ahead"):
        out += [LgbmQuantile(market, horizon), Lear(market, horizon)]
        if market == "GDAM":
            out.append(LgbmSpread(market, horizon))
    else:
        from iexf.models.long_horizon import LgbmLong, RidgeLong
        from iexf.models.seasonal_curve import SeasonalCurve

        out += [SeasonalCurve(market, horizon), LgbmLong(market, horizon)]
        out.append(RidgeLong(market, horizon))
    if names:
        out = [m for m in out if m.name in names or m.name == "seasonal_naive"]
    return out


def run_backtests(conn, view, markets, horizons, since, to, names=None, audit=True) -> None:
    """Backtest the model set of each market and horizon and write the reports."""
    from iexf.backtest import harness, report
    from iexf.forecast import issue as fc
    from iexf.models import ensemble

    out_dir, data_dir = ROOT / "docs/reports/backtests", ROOT / "data/backtests"
    for market in markets:
        for horizon in horizons:
            models = _models(market, horizon, names)
            train_days = fc.TRAIN_DAYS.get(horizon, fc.DEFAULT_TRAIN_DAYS)
            results = harness.run_many(
                models, view, market, horizon, since, to, train_days, log=print
            )
            ens_name, ens_members = ensemble.members_for(horizon)
            members = [r for r in results if r.model in ens_members]
            if len(members) == len(ens_members):
                results.append(ensemble.combine(members, ens_name))
            audited = 0
            if audit:
                issues = harness.issue_times(horizon, since, to)
                sample = issues[:: max(1, len(issues) // 5)][:5]
                audits = [
                    harness.audit_leakage(
                        lambda m=market, h=horizon, i=i: _models(m, h, names)[i],
                        view,
                        market,
                        horizon,
                        sample,
                        60 if train_days == 365 else 365,
                    )
                    for i in range(len(models))
                ]
                audited = min(audits)
            for result in results:
                if result.forecasts.is_empty():
                    print(f"{market} {horizon} {result.model}: no forecast in the window")
                    continue
                run_id, path = report.write(result, out_dir, data_dir, conn, audited)
                print(
                    f"{market} {horizon} {result.model}: run {run_id}, leakage audit on "
                    f"{audited} issues, {path.name}"
                )


def _backtest(args: argparse.Namespace) -> int:
    from iexf import features
    from iexf.backtest import harness
    from iexf.store import db

    with db.connect() as conn:
        db.migrate(conn)
        view = features.DataView.load(conn, ROOT / "config/weather_points.yaml")
        run_backtests(
            conn,
            view,
            args.market or ("DAM", "GDAM"),
            args.horizon or tuple(harness.schedule_spec()["schedule"]),
            args.since,
            args.to,
            args.model,
            not args.no_audit,
        )
    return 0


def _refresh(conn) -> None:
    """Fetch what has been published since the last run: prices and weather.

    Every source is tried even if an earlier one fails; the failures are raised together
    at the end so the caller can record them and still issue (flagged) forecasts."""
    from iexf.ingest import iex, weather

    today = datetime.now(iex.IST).date()
    errors = []
    for market in PRICE_MARKETS:
        try:
            iex.ingest_prices(conn, market, today - timedelta(days=7), today + timedelta(days=1))
        except Exception as exc:
            errors.append(f"prices {market}: {exc}")
    try:
        weather.ingest_weather(
            conn, ROOT / "config/weather_points.yaml", today - timedelta(days=14), today
        )
    except Exception as exc:
        errors.append(f"weather: {exc}")
    if errors:
        raise RuntimeError("; ".join(errors))


def _rebacktest(conn, view) -> list[str]:
    """Backtest the trailing window, then offer each family for promotion, best first."""
    from iexf.backtest import compare, harness
    from iexf.ingest.iex import IST
    from iexf.monitor import status
    from iexf.registry import registry

    today = datetime.now(IST).date()
    since = today - timedelta(days=status.spec()["cycle_backtest_days"])
    horizons = tuple(harness.schedule_spec()["schedule"])
    run_backtests(conn, view, ("DAM", "GDAM"), horizons, since, today - timedelta(days=1))
    notes = []
    for market in ("DAM", "GDAM"):
        for horizon in horizons:
            compare.write(
                conn, market, horizon, ROOT / "data/backtests", ROOT / "docs/reports/backtests"
            )
            runs = [
                r
                for model in compare.latest_runs(conn, market, horizon)
                if model != registry.BASELINE
                and (r := registry.latest_run(conn, market, horizon, model)) is not None
            ]
            for run in sorted(runs, key=lambda r: r.rmae):
                try:
                    out = registry.promote(conn, market, horizon, run.model)
                    notes.append(f"{market} {horizon}: {out['family']} promoted, {out['reason']}")
                    break
                except registry.PromotionRefused as exc:
                    notes.append(f"{market} {horizon}: {run.model} refused, {exc}")
            demoted = registry.demote_if_beaten(conn, market, horizon)
            if demoted:
                notes.append(f"{market} {horizon}: baseline takes over, {demoted['reason']}")
    return notes


def _daily(args: argparse.Namespace) -> int:
    from iexf.forecast import cycle
    from iexf.ingest.iex import IST
    from iexf.store import db

    now = _aware(args.now) if args.now else datetime.now(IST)
    with db.connect() as conn:
        db.migrate(conn)
        refresh = None if args.no_refresh else _refresh
        if args.job == "daily":
            out = cycle.daily(conn, now, cycle.default_view, refresh)
        else:
            out = cycle.cycle(
                conn,
                now,
                cycle.default_view,
                refresh,
                None if args.no_backtest else _rebacktest,
                ROOT / "docs/reports/cycles",
            )
    for i in out["issues"]:
        print(f"{i['market']} {i['horizon']}: {i['status']} {i.get('why', '')}")
    for note in out.get("promotions", []):
        print(note)
    if out["failed_checks"]:
        print("failed checks:", ", ".join(out["failed_checks"]))
    if out.get("refresh_error"):
        print("data refresh failed:", out["refresh_error"], file=sys.stderr)
    # A missed issue or a failed refresh turns the workflow red; a degraded issue raises
    # an alert but is a delivered forecast.
    missed = any(i["status"] == "missed" for i in out["issues"])
    return 1 if missed or out.get("refresh_error") else 0


def _backup(args: argparse.Namespace) -> int:
    from iexf.store import backup

    path = backup.dump(os.environ["DATABASE_URL"], args.out)
    print(f"backup written: {path} ({path.stat().st_size:,} bytes)")
    key = backup.to_blob(path)
    print(f"copied to the blob store as {key}" if key else "no blob store set: local copy only")
    return 0


def _aware(value: datetime) -> datetime:
    from iexf.ingest.iex import IST

    return value if value.tzinfo else value.replace(tzinfo=IST)


def _status(args: argparse.Namespace) -> int:
    from iexf.ingest.iex import IST
    from iexf.monitor import status
    from iexf.store import db

    now = _aware(args.now) if args.now else datetime.now(IST)
    with db.connect() as conn:
        checks = status.all_checks(conn, now)
        for c in checks:
            print(f"{'ok  ' if c.ok else 'FAIL'} {c.kind:13} {c.name:22} {c.detail}")
        for t in status.tracking(conn, now):
            rmae = f"{t['rmae']:.3f}" if t["rmae"] is not None else "n/a"
            print(
                f"track {t['market']} {t['horizon']}: MAE {t['mae']:,.0f} vs naive "
                f"{t['naive_mae']:,.0f} (relative {rmae}) on {t['blocks']} blocks, "
                f"{t['degraded_share']:.0%} degraded"
            )
    return 0 if all(c.ok for c in checks) else 1


def _quality(_: argparse.Namespace) -> int:
    from iexf.monitor import quality
    from iexf.store import db

    ok = True
    with db.connect() as conn:
        for market in PRICE_MARKETS:
            r = quality.check_prices(conn, market)
            ok &= r.ok
            print(
                f"{market}: {r.first_date}..{r.last_date} days {r.days_complete}/{r.days_expected}"
                f" complete, missing {len(r.missing_days)}, partial {len(r.partial_days)},"
                f" out of bounds {len(r.out_of_bounds)}, no rule {r.no_rule},"
                f" congested blocks {r.congested_blocks}/{r.total_blocks}"
            )
            for day in r.missing_days[:20]:
                print(f"  missing day {day}")
            for day, n in list(r.partial_days.items())[:20]:
                print(f"  partial day {day}: {n}/96 blocks")
            for day, block, price in r.out_of_bounds[:20]:
                print(f"  out of bounds {day} block {block}: {price}")
        for market in CURVE_MARKETS:
            c = quality.check_curves(conn, market)
            print(
                f"{market} curves: {c.blocks} blocks, crossing in MCP bucket {c.exact_bucket},"
                f" within one bucket {c.within_one_bucket}"
                f" ({c.share_within_tolerance:.1%}), flagged {len(c.flagged)}"
            )
    return 0 if ok else 1


def _migrate(_: argparse.Namespace) -> int:
    from iexf.store import db, load

    with db.connect() as conn:
        print("applied:", db.migrate(conn) or "nothing new")
        print("market_rule rows:", load.seed_market_rule(conn, ROOT / "config/market_rule.yaml"))
    return 0


def _rebuild(args: argparse.Namespace) -> int:
    from iexf.ingest import iex, iex_curves, weather
    from iexf.store import db, load

    tables = tuple(args.only) if args.only else load.REBUILDABLE
    with db.connect() as conn, conn.transaction():
        # one transaction: if the rebuild fails, the tables are left as they were
        load.clear_parsed(conn, tables)
        if "price_actual" in tables:
            print("price rows:", iex.rebuild_prices(conn))
        if "clearing_curve" in tables:
            print("curve rows:", iex_curves.rebuild_curves(conn))
        if "weather" in tables:
            n = weather.rebuild_weather(conn, ROOT / "config/weather_points.yaml")
            print("weather rows:", n)
    return 0


def _publish(_: argparse.Namespace) -> int:
    from iexf.store import db, publish

    target = os.environ.get("PUBLISH_DATABASE_URL")
    if not target:
        print("PUBLISH_DATABASE_URL is not set: nothing published")
        return 0
    with db.connect() as src, db.connect(target) as dst:
        out = publish.publish(src, dst)
    print("published:", ", ".join(f"{t} {n:,}" for t, n in out.items() if n) or "nothing new")
    return 0


def _raw_push(_: argparse.Namespace) -> int:
    from iexf.store import db, raw

    with db.connect() as conn:
        db.migrate(conn)
        done, missing = raw.push_all(conn)
    print(f"raw files in the blob store: {done}; recorded but not on this machine: {missing}")
    return 0


def _raw_check(_: argparse.Namespace) -> int:
    from iexf.store import db, raw

    with db.connect() as conn:
        ok, missing, bad = raw.check_all(conn)
    print(f"raw files matching their SHA-256: {ok}; missing: {len(missing)}; corrupt: {len(bad)}")
    for path in (bad + missing)[:20]:
        print(f"  {'corrupt' if path in bad else 'missing'}: {path}")
    return 1 if missing or bad else 0


def _grid_report(args: argparse.Namespace) -> int:
    from iexf.ingest import grid_monthly
    from iexf.store import db

    with db.connect() as conn:
        db.migrate(conn)
        for item in args.pdf:
            if item.startswith("https://"):
                n = grid_monthly.ingest_report_url(conn, item)
            else:
                n = grid_monthly.ingest_report(conn, Path(item))
            print(item.rsplit("/", 1)[-1], "state rows written:", n)
    return 0


def _issue_time(args: argparse.Namespace) -> datetime:
    """The issue time asked for, or the scheduled issue hour today (IST) if already past."""
    from iexf.backtest import harness
    from iexf.ingest.iex import IST

    if args.issue:
        return _aware(args.issue)
    now = datetime.now(IST)
    scheduled = now.replace(
        hour=harness.schedule_spec()["issue_hour"], minute=0, second=0, microsecond=0
    )
    return min(now.replace(second=0, microsecond=0), scheduled)


SHORT = ("day_ahead", "week_ahead")


def _train(args: argparse.Namespace) -> int:
    from iexf import features
    from iexf.forecast import issue as fc
    from iexf.registry import registry
    from iexf.store import db

    when = _issue_time(args)
    with db.connect() as conn:
        db.migrate(conn)
        view = features.DataView.load(conn, ROOT / "config/weather_points.yaml")
        for market in args.market or ("DAM", "GDAM"):
            for horizon in args.horizon or SHORT:
                champ = registry.champion(conn, market, horizon)
                families: list[str] = args.family or list(
                    dict.fromkeys([registry.BASELINE, *([champ["family"]] if champ else [])])
                )
                for family in families:
                    vid = fc.train(conn, view, market, horizon, family, when)
                    print(f"{market} {horizon}: trained {vid}")
    return 0


def _forecast(args: argparse.Namespace) -> int:
    from iexf import features
    from iexf.forecast import issue as fc
    from iexf.store import db

    when = _issue_time(args)
    with db.connect() as conn:
        db.migrate(conn)
        view = features.DataView.load(conn, ROOT / "config/weather_points.yaml")
        for market in args.market or ("DAM", "GDAM"):
            for horizon in args.horizon or SHORT:
                out = fc.issue(conn, view, market, horizon, when, ROOT / "data/snapshots")
                print(
                    f"{market} {horizon} issued {when.isoformat()}: {out['blocks']} blocks from "
                    f"{out['family']}, {out['missing']} not issued, "
                    f"degraded={out['degraded']} {'; '.join(out['reasons'])}"
                )
    return 0


def _promote(args: argparse.Namespace) -> int:
    from iexf.registry import registry
    from iexf.store import db

    with db.connect() as conn:
        db.migrate(conn)
        try:
            if args.revert:
                out = registry.revert(conn, args.market, args.horizon, args.revert)
            else:
                out = registry.promote(conn, args.market, args.horizon, args.family)
        except registry.PromotionRefused as exc:
            print(f"refused: {exc}", file=sys.stderr)
            return 1
        print(f"{args.market} {args.horizon}: champion is {out['family']} ({out['reason']})")
    return 0


def _compare(args: argparse.Namespace) -> int:
    from iexf.backtest import compare
    from iexf.store import db

    with db.connect() as conn:
        for market in args.market or ("DAM", "GDAM"):
            for horizon in args.horizon or SHORT:
                path = compare.write(
                    conn, market, horizon, ROOT / "data/backtests", ROOT / "docs/reports/backtests"
                )
                print(f"{market} {horizon}: {path.name if path else 'no backtest runs'}")
    return 0


# Commands that write data or train: they run one at a time (store.db.job_lock). Checks
# and reports (watch, status, quality, compare, raw-check) and migrate do not wait.
LOCKED = frozenset(
    {
        "ingest",
        "features",
        "backtest",
        "rebuild",
        "publish",
        "raw-push",
        "grid-report",
        "train",
        "forecast",
        "promote",
        "daily",
        "cycle",
        "backup",
    }
)


def main(argv: list[str] | None = None) -> int:
    # LightGBM threads busy-wait by default; two jobs on one machine then starve each other.
    os.environ.setdefault("OMP_WAIT_POLICY", "PASSIVE")
    parser = argparse.ArgumentParser(prog="iexf")
    sub = parser.add_subparsers(dest="command", required=True)
    w = sub.add_parser("watch", help="re-run all checks on every save")
    w.add_argument("--once", action="store_true", help="run the checks once and exit")
    w.set_defaults(func=lambda a: watch.run(once=a.once))
    ing = sub.add_parser("ingest", help="fetch, store raw, parse and load IEX data")
    ing.add_argument("what", choices=["prices", "curves", "weather"])
    ing.add_argument("--market", action="append", choices=PRICE_MARKETS)
    ing.add_argument("--since", type=date.fromisoformat)
    ing.add_argument("--to", type=date.fromisoformat)
    ing.add_argument("--budget", type=int, default=600, help="curve requests per run")
    ing.set_defaults(func=_ingest)
    feat = sub.add_parser("features", help="build and snapshot features for an issue time")
    feat.add_argument("--issue", type=datetime.fromisoformat, help="issue time, IST if no offset")
    feat.add_argument("--horizon", action="append")
    feat.add_argument("--market", action="append", choices=("DAM", "GDAM"))
    feat.set_defaults(func=_features)
    bt = sub.add_parser("backtest", help="rolling-origin backtest of the models")
    bt.add_argument("--since", type=date.fromisoformat, required=True)
    bt.add_argument("--to", type=date.fromisoformat, required=True)
    bt.add_argument("--market", action="append", choices=("DAM", "GDAM"))
    bt.add_argument("--horizon", action="append")
    bt.add_argument("--no-audit", action="store_true")
    bt.add_argument("--model", action="append", help="limit to these models (baseline always runs)")
    bt.set_defaults(func=_backtest)
    sub.add_parser("quality", help="data quality report").set_defaults(func=_quality)
    sub.add_parser("migrate", help="apply migrations, seed market_rule").set_defaults(func=_migrate)
    reb = sub.add_parser("rebuild", help="rebuild parsed tables from raw")
    reb.add_argument(
        "--only", action="append", choices=("price_actual", "clearing_curve", "weather")
    )
    reb.set_defaults(func=_rebuild)
    sub.add_parser(
        "publish", help="copy what the web app reads to PUBLISH_DATABASE_URL (new rows only)"
    ).set_defaults(func=_publish)
    sub.add_parser(
        "raw-push", help="copy recorded raw files on this machine to the Blob store"
    ).set_defaults(func=_raw_push)
    sub.add_parser(
        "raw-check", help="check every recorded raw file on this machine against its hash"
    ).set_defaults(func=_raw_check)
    grid = sub.add_parser(
        "grid-report",
        help="load Grid-India monthly report PDFs: files, or https addresses "
        "(the site answers only from Indian networks)",
    )
    grid.add_argument("pdf", nargs="+")
    grid.set_defaults(func=_grid_report)
    for name, func, text in (
        ("train", _train, "fit and register model versions (baseline and champion)"),
        ("forecast", _forecast, "issue a forecast from the champion into the forecast table"),
        ("compare", _compare, "write the model comparison report from the newest backtests"),
    ):
        c = sub.add_parser(name, help=text)
        c.add_argument("--market", action="append", choices=("DAM", "GDAM"))
        c.add_argument("--horizon", action="append", choices=(*SHORT, "month_ahead", "year_ahead"))
        if name != "compare":
            c.add_argument("--issue", type=datetime.fromisoformat, help="IST if no offset")
        if name == "train":
            c.add_argument("--family", action="append")
        c.set_defaults(func=func)
    pr = sub.add_parser("promote", help="make a model family champion if its backtest earns it")
    pr.add_argument("--market", required=True, choices=("DAM", "GDAM"))
    pr.add_argument("--horizon", required=True)
    pr.add_argument("--family")
    pr.add_argument("--revert", metavar="WHY", help="undo the last promotion")
    pr.set_defaults(func=_promote)
    for job, text in (
        ("daily", "refresh data, then issue day-ahead and week-ahead (idempotent)"),
        ("cycle", "15-day cycle: refresh, backtest, promote, retrain, issue all horizons, report"),
    ):
        c = sub.add_parser(job, help=text)
        c.add_argument("--now", type=datetime.fromisoformat, help="run as of this time (IST)")
        c.add_argument("--no-refresh", action="store_true", help="do not fetch new data")
        if job == "cycle":
            c.add_argument("--no-backtest", action="store_true", help="skip backtest and promotion")
        c.set_defaults(func=_daily, job=job)
    bk = sub.add_parser("backup", help="pg_dump the database (custom format)")
    bk.add_argument("--out", type=Path, default=ROOT / "var/backups")
    bk.set_defaults(func=_backup)
    st = sub.add_parser("status", help="data freshness, missed issues, drift; exit 1 on a failure")
    st.add_argument("--now", type=datetime.fromisoformat)
    st.set_defaults(func=_status)
    for name, stage in NOT_BUILT.items():
        sub.add_parser(name, help=f"built in Stage {stage}")
    args = parser.parse_args(argv)
    if hasattr(args, "func"):
        if args.command not in LOCKED:
            return args.func(args)
        from iexf.store import db

        with db.job_lock():
            return args.func(args)
    print(f"iexf {args.command}: built in Stage {NOT_BUILT[args.command]}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
