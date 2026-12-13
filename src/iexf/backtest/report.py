"""Score a backtest and write its report (Markdown and HTML) and its metric rows."""

from __future__ import annotations

import hashlib
import html
import subprocess
from pathlib import Path

import polars as pl
import psycopg

from iexf.backtest import metrics
from iexf.backtest.harness import BacktestResult

LONG = ("month_ahead", "year_ahead")
SHOW = [
    "n",
    "mae",
    "naive_mae",
    "rmae",
    "rmse",
    "smape",
    "pinball_50",
    "coverage_10_90",
    "n_at_cap",
    "cap_hit_rate",
]


def _md_table(df: pl.DataFrame) -> str:
    def cell(v: object) -> str:
        if v is None:
            return ""
        if isinstance(v, float):
            return f"{v:,.3f}" if abs(v) < 10 else f"{v:,.0f}"
        return f"{v:,}" if isinstance(v, int) else str(v)

    head = "| " + " | ".join(df.columns) + " |"
    rule = "|" + "|".join("---" for _ in df.columns) + "|"
    body = ["| " + " | ".join(cell(v) for v in row) + " |" for row in df.iter_rows()]
    return "\n".join([head, rule, *body])


def _commit() -> str | None:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True
        )
        return out.stdout.strip() or None
    except OSError:
        return None


def write(
    result: BacktestResult,
    out_dir: Path,
    data_dir: Path,
    conn: psycopg.Connection | None = None,
    audited: int = 0,
) -> tuple[str, Path]:
    """Persist forecasts (Parquet), metrics (database, if given) and the report."""
    f = result.forecasts
    if f.is_empty():
        raise ValueError(f"{result.market} {result.horizon}: the backtest produced no forecast")
    lead = "lead_day"
    if result.horizon in LONG:
        f = f.with_columns((pl.col("lead_day") // 30).alias("lead_month"))
        lead = "lead_month"
    scored = metrics.score(f, lead)
    first, last = f["issue_time"].min(), f["issue_time"].max()
    issues = f["issue_time"].n_unique()
    run_id = hashlib.sha256(
        f"{result.model}|{result.market}|{result.horizon}|{first}|{last}|{f.height}|"
        f"{result.train_days}|{_commit()}|{f['q50'].sum()!r}".encode()
    ).hexdigest()[:12]
    data_dir.mkdir(parents=True, exist_ok=True)
    fpath = data_dir / f"{result.market}_{result.horizon}_{result.model}_{run_id}.parquet"
    f.write_parquet(fpath)

    overall = scored.filter((pl.col("lead") == "all") & (pl.col("block_group") == "all"))
    by_group = scored.filter((pl.col("lead") == "all") & (pl.col("block_group") != "all"))
    by_lead = scored.filter((pl.col("lead") != "all") & (pl.col("block_group") == "all")).sort(
        pl.col("lead").cast(pl.Int32)
    )
    known = f.filter(pl.col("actual").is_not_null()).height
    lines = [
        f"# Backtest: {result.model}, {result.market}, {result.horizon}",
        "",
        f"Run `{run_id}`. Issues {first:%Y-%m-%d} to {last:%Y-%m-%d} ({issues} issues, "
        f"{result.refits} refits). {f.height:,} block forecasts, of which {known:,} have a "
        "known outcome and are scored. Prices in Rs/MWh. All figures are out of sample.",
        "",
        f"Scheduled issues with no forecast (not enough history): {result.skipped}. "
        + (
            f"Leakage audit: passed on {audited} sampled issues."
            if audited
            else "Leakage audit: not run for this report."
        ),
        "",
        "`rmae` is this model's MAE divided by the seasonal-naive MAE on the same rows "
        "(below 1 beats the baseline). `coverage_10_90` is the share of outcomes between "
        "P10 and P90 (80% if calibrated). `cap_hit_rate` is the share of blocks that "
        "cleared at the cap whose P90 reached 95% of the cap.",
        "",
        "## Overall",
        "",
        _md_table(overall.select(SHOW)),
        "",
        "## By time of day",
        "",
        _md_table(by_group.select("block_group", *SHOW).sort("block_group")),
        "",
        f"## By {'lead month' if lead == 'lead_month' else 'lead day'}",
        "",
        _md_table(by_lead.select("lead", *SHOW)),
    ]
    if result.horizon in LONG:
        ls = metrics.level_and_shape(f)
        lines += [
            "",
            "## Monthly level and daily shape, by lead month",
            "",
            "Delivery months at least 90% covered by the issue. `level_mae` is the error on "
            "the monthly average price; `shape_mae` is the error on each block's ratio to the "
            "monthly average.",
            "",
            _md_table(ls),
        ]
    out_dir.mkdir(parents=True, exist_ok=True)
    md = out_dir / f"{result.market}_{result.horizon}_{result.model}.md"
    text = "\n".join(lines) + "\n"
    md.write_text(text)
    md.with_suffix(".html").write_text(
        "<!doctype html><meta charset='utf-8'><title>"
        + html.escape(lines[0][2:])
        + "</title><pre style='font:14px/1.5 ui-monospace,monospace;padding:2rem'>"
        + html.escape(text)
        + "</pre>\n"
    )
    if conn is not None:
        with conn.transaction():
            conn.execute("DELETE FROM backtest_metric WHERE run_id = %s", (run_id,))
            conn.execute("DELETE FROM backtest_run WHERE run_id = %s", (run_id,))
            conn.execute(
                "INSERT INTO backtest_run (run_id, created_at, model, market, horizon, "
                " first_issue, last_issue, issues, code_commit, forecast_path, skipped) "
                "VALUES (%s, now(), %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (
                    run_id,
                    result.model,
                    result.market,
                    result.horizon,
                    first,
                    last,
                    issues,
                    _commit(),
                    str(fpath.name),
                    result.skipped,
                ),
            )
            long = scored.unpivot(index=["lead", "block_group", "n"], variable_name="metric")
            for lead_v, group, n, metric, value in long.iter_rows():
                conn.execute(
                    "INSERT INTO backtest_metric VALUES (%s,%s,%s,%s,%s,%s)",
                    (run_id, lead_v, group, metric, value, n),
                )
    return run_id, md
