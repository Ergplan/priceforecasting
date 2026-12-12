"""Side-by-side comparison of the models backtested for one market and horizon.

Reads the forecasts of the newest run of each model and reports each model against
the seasonal naive overall, by time of day, by season and by day type, and names
the regimes (season x day type x time of day) in which a model loses to the baseline.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path

import polars as pl
import psycopg
import yaml

from iexf.backtest import metrics
from iexf.backtest.report import _md_table

ROOT = Path(__file__).resolve().parents[3]
SHOW = [
    "n",
    "mae",
    "naive_mae",
    "rmae",
    "pinball_10",
    "pinball_50",
    "pinball_90",
    "coverage_10_90",
    "cap_hit_rate",
]
MIN_REGIME_ROWS = 500


@cache
def seasons() -> dict[int, str]:
    spec = yaml.safe_load((ROOT / "config/seasons.yaml").read_text())["seasons"]
    out = {m: name for name, months in spec.items() for m in months}
    if sorted(out) != list(range(1, 13)):
        raise ValueError("seasons must cover the twelve months exactly once")
    return out


def with_regime(f: pl.DataFrame) -> pl.DataFrame:
    return metrics.with_block_group(f).with_columns(
        pl.col("delivery_date")
        .dt.month()
        .replace_strict(seasons(), return_dtype=pl.String)
        .alias("season"),
        pl.when(pl.col("delivery_date").dt.weekday() >= 6)
        .then(pl.lit("weekend"))
        .otherwise(pl.lit("weekday"))
        .alias("day_type"),
    )


def by(f: pl.DataFrame, *groups: str) -> pl.DataFrame:
    df = with_regime(f.filter(pl.col("actual").is_not_null()))
    aggs = metrics.point_and_quantile_metrics()
    out = df.group_by(*groups).agg(aggs) if groups else df.select(aggs)
    return out.sort(groups) if groups else out


def latest_runs(conn: psycopg.Connection, market: str, horizon: str) -> dict[str, tuple[str, str]]:
    """model -> (run id, forecast file) for the newest run of each model."""
    rows = conn.execute(
        "SELECT DISTINCT ON (model) model, run_id, forecast_path FROM backtest_run "
        "WHERE market = %s AND horizon = %s ORDER BY model, created_at DESC",
        (market, horizon),
    ).fetchall()
    return {model: (run_id, path) for model, run_id, path in rows}


def compare(frames: dict[str, pl.DataFrame], market: str, horizon: str) -> str:
    """Markdown comparison of models given each model's backtest forecasts."""
    lines = [f"# {market} {horizon}: models against the seasonal naive", ""]
    lines += [
        "Out-of-sample backtest figures, Rs/MWh. `rmae` below 1 beats the baseline on the "
        "same rows. `coverage_10_90` should be near 0.80.",
        "",
        "## Overall",
        "",
    ]
    overall = pl.concat(
        [by(f).select(pl.lit(name).alias("model"), *SHOW) for name, f in frames.items()]
    ).sort("rmae")
    lines += [_md_table(overall), ""]
    for title, group in (
        ("time of day", "block_group"),
        ("season", "season"),
        ("day type", "day_type"),
    ):
        table = pl.concat(
            [
                by(f, group).select(
                    pl.lit(name).alias("model"), group, "n", "mae", "rmae", "coverage_10_90"
                )
                for name, f in frames.items()
            ]
        ).sort(group, "rmae")
        lines += [f"## By {title}", "", _md_table(table), ""]
    lines += ["## Regimes where a model loses to the baseline", ""]
    lost = []
    for name, f in frames.items():
        if name == "seasonal_naive":
            continue
        regimes = by(f, "season", "day_type", "block_group").filter(
            (pl.col("n") >= MIN_REGIME_ROWS) & (pl.col("rmae") >= 1.0)
        )
        lost.append(
            regimes.select(
                pl.lit(name).alias("model"),
                "season",
                "day_type",
                "block_group",
                "n",
                "mae",
                "naive_mae",
                "rmae",
            )
        )
    lost_all = pl.concat(lost) if lost else pl.DataFrame()
    if lost_all.is_empty():
        lines += [
            f"None: in every season, day type and time-of-day group with at least "
            f"{MIN_REGIME_ROWS} scored blocks, every model beats the baseline.",
            "",
        ]
    else:
        lines += [_md_table(lost_all.sort("rmae", descending=True)), ""]
    worst = []
    for name, f in frames.items():
        if name == "seasonal_naive":
            continue
        regimes = by(f, "season", "day_type", "block_group").filter(pl.col("n") >= MIN_REGIME_ROWS)
        worst.append(
            regimes.sort("rmae", descending=True)
            .head(3)
            .select(
                pl.lit(name).alias("model"), "season", "day_type", "block_group", "n", "mae", "rmae"
            )
        )
    if worst:
        lines += ["## Each model's three weakest regimes", "", _md_table(pl.concat(worst)), ""]
    return "\n".join(lines)


def write(
    conn: psycopg.Connection, market: str, horizon: str, data_dir: Path, out_dir: Path
) -> Path | None:
    runs = latest_runs(conn, market, horizon)
    if not runs:
        return None
    frames = {m: pl.read_parquet(data_dir / path) for m, (_, path) in sorted(runs.items())}
    text = compare(frames, market, horizon)
    text += "\nRuns: " + ", ".join(f"{m} `{rid}`" for m, (rid, _) in sorted(runs.items())) + "\n"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{market}_{horizon}_comparison.md"
    path.write_text(text)
    return path
