"""Accuracy metrics. All are computed on issued forecasts against final actuals."""

from __future__ import annotations

from functools import cache
from pathlib import Path

import polars as pl
import yaml

ROOT = Path(__file__).resolve().parents[3]
QUANTILES = (0.1, 0.5, 0.9)


@cache
def block_groups() -> dict[int, str]:
    spec = yaml.safe_load((ROOT / "config/block_groups.yaml").read_text())["groups"]
    out: dict[int, str] = {}
    for name, spans in spec.items():
        for lo, hi in spans:
            for b in range(lo, hi + 1):
                if b in out:
                    raise ValueError(f"block {b} is in two groups")
                out[b] = name
    if sorted(out) != list(range(1, 97)):
        raise ValueError("block groups must cover blocks 1 to 96 exactly once")
    return out


def with_block_group(df: pl.DataFrame) -> pl.DataFrame:
    return df.with_columns(
        pl.col("block").replace_strict(block_groups(), return_dtype=pl.String).alias("block_group")
    )


def pinball(actual: pl.Expr, pred: pl.Expr, q: float) -> pl.Expr:
    diff = actual - pred
    return pl.when(diff >= 0).then(q * diff).otherwise((q - 1) * diff)


def point_and_quantile_metrics() -> list[pl.Expr]:
    """Aggregations over rows with columns actual, q10, q50, q90, naive, cap."""
    err = pl.col("q50") - pl.col("actual")
    at_cap = pl.col("actual") >= pl.col("cap") - 0.5
    return [
        pl.len().alias("n"),
        err.abs().mean().alias("mae"),
        (err**2).mean().sqrt().alias("rmse"),
        (2 * err.abs() / (pl.col("q50").abs() + pl.col("actual").abs()))
        .filter((pl.col("q50").abs() + pl.col("actual").abs()) > 0)
        .mean()
        .alias("smape"),
        (pl.col("naive") - pl.col("actual")).abs().mean().alias("naive_mae"),
        pl.col("naive").is_not_null().sum().alias("n_naive"),
        # relative MAE on exactly the rows where the naive reference exists
        (
            err.abs().filter(pl.col("naive").is_not_null()).mean()
            / (pl.col("naive") - pl.col("actual")).abs().mean()
        ).alias("rmae"),
        pinball(pl.col("actual"), pl.col("q10"), 0.1).mean().alias("pinball_10"),
        pinball(pl.col("actual"), pl.col("q50"), 0.5).mean().alias("pinball_50"),
        pinball(pl.col("actual"), pl.col("q90"), 0.9).mean().alias("pinball_90"),
        ((pl.col("actual") >= pl.col("q10")) & (pl.col("actual") <= pl.col("q90")))
        .mean()
        .alias("coverage_10_90"),
        at_cap.sum().alias("n_at_cap"),
        # of the blocks that cleared at the cap, the share whose P90 reached 95% of it
        (pl.col("q90") >= 0.95 * pl.col("cap")).filter(at_cap).mean().alias("cap_hit_rate"),
    ]


def score(forecasts: pl.DataFrame, lead_col: str = "lead_day") -> pl.DataFrame:
    """Metrics overall, by lead, by block group, and by both. Rows without an actual are dropped."""
    df = with_block_group(forecasts.filter(pl.col("actual").is_not_null())).with_columns(
        pl.col(lead_col).cast(pl.String).alias("lead")
    )
    aggs = point_and_quantile_metrics()
    parts = [
        df.select(aggs).with_columns(
            pl.lit("all").alias("lead"), pl.lit("all").alias("block_group")
        ),
        df.group_by("lead").agg(aggs).with_columns(pl.lit("all").alias("block_group")),
        df.group_by("block_group").agg(aggs).with_columns(pl.lit("all").alias("lead")),
        df.group_by("lead", "block_group").agg(aggs),
    ]
    cols = [
        "lead",
        "block_group",
        *[c for c in parts[0].columns if c not in ("lead", "block_group")],
    ]
    return pl.concat([p.select(cols) for p in parts], how="vertical_relaxed")


def level_and_shape(forecasts: pl.DataFrame) -> pl.DataFrame:
    """For long horizons: error on the monthly average price, and on the daily shape.

    Level: per issue and delivery month, |mean(q50) - mean(actual)| over the blocks
    forecast, for months of which the issue covers at least 90% of the days (a
    30-day horizon issued on the 1st starts on the 2nd, so it never covers a whole
    month). Shape: per issue, month and block, the block mean divided by the
    month mean, forecast against actual.
    """
    df = forecasts.filter(pl.col("actual").is_not_null()).with_columns(
        pl.col("delivery_date").dt.truncate("1mo").alias("month")
    )
    full = (
        df.group_by("issue_time", "month")
        .agg(
            pl.col("delivery_date").n_unique().alias("days"),
            pl.col("month").first().dt.month_end().dt.day().alias("month_days"),
            pl.col("lead_day").min().alias("first_lead"),
            pl.col("q50").mean().alias("f_level"),
            pl.col("actual").mean().alias("a_level"),
            pl.col("naive").mean().alias("n_level"),
        )
        .filter(pl.col("days") >= 0.9 * pl.col("month_days"))
        .with_columns((pl.col("first_lead") // 30).alias("lead_month"))
    )
    shape = (
        df.join(
            full.select("issue_time", "month", "f_level", "a_level", "lead_month"),
            on=["issue_time", "month"],
        )
        .group_by("issue_time", "month", "lead_month", "block")
        .agg(
            (pl.col("q50").mean() / pl.col("f_level").first()).alias("f_shape"),
            (pl.col("actual").mean() / pl.col("a_level").first()).alias("a_shape"),
        )
        .group_by("lead_month")
        .agg((pl.col("f_shape") - pl.col("a_shape")).abs().mean().alias("shape_mae"))
    )
    level = full.group_by("lead_month").agg(
        pl.len().alias("months"),
        (pl.col("f_level") - pl.col("a_level")).abs().mean().alias("level_mae"),
        ((pl.col("f_level") - pl.col("a_level")).abs() / pl.col("a_level"))
        .mean()
        .alias("level_mape"),
        (pl.col("n_level") - pl.col("a_level")).abs().mean().alias("naive_level_mae"),
    )
    return level.join(shape, on="lead_month", how="left").sort("lead_month")
