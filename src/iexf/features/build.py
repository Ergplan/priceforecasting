"""The single feature path (invariant 1).

`build(view, issue_time, horizon, market)` returns one row per target block and uses
only rows of the view with available_at <= issue_time. Training, backtest and
production all call this function; nothing else may assemble features.
"""

from __future__ import annotations

import hashlib
import math
from datetime import UTC, date, datetime, timedelta
from functools import cache
from pathlib import Path
from zoneinfo import ZoneInfo

import holidays
import polars as pl
import yaml

from iexf.features.view import SERIES, DataView

IST = ZoneInfo("Asia/Kolkata")
ROOT = Path(__file__).resolve().parents[3]
LAGS = (1, 2, 3, 7)
GROUPS = {
    "calendar",
    "price_recent",
    "price_seasonal",
    "rtm_recent",
    "weather_forecast",
    "weather_normal",
    "curve",
}
KEY = ["delivery_date", "block"]


@cache
def horizon_spec(name: str) -> dict:
    spec = yaml.safe_load((ROOT / "config/horizons.yaml").read_text())["horizons"]
    if name not in spec:
        raise KeyError(f"unknown horizon {name!r}")
    return spec[name]


@cache
def _holidays(year: int) -> frozenset[date]:
    return frozenset(holidays.country_holidays("IN", years=year).keys())


def _targets(issue_time: datetime, spec: dict, market: str) -> pl.DataFrame:
    d0 = issue_time.astimezone(IST).date()
    days = [d0 + timedelta(days=k) for k in range(spec["first_day"], spec["last_day"] + 1)]
    return pl.DataFrame(
        {
            "delivery_date": [d for d in days for _ in range(96)],
            "block": list(range(1, 97)) * len(days),
        },
        schema={"delivery_date": pl.Date(), "block": pl.Int32()},
    ).with_columns(
        pl.lit(market).alias("market"),
        pl.lit(issue_time).alias("issue_time"),
        (pl.col("delivery_date") - pl.lit(d0)).dt.total_days().cast(pl.Int32).alias("lead_day"),
    )


def _calendar(t: pl.DataFrame) -> pl.DataFrame:
    dates = t["delivery_date"].unique().to_list()
    hol = pl.DataFrame(
        {"delivery_date": dates, "is_holiday": [int(d in _holidays(d.year)) for d in dates]},
        schema={"delivery_date": pl.Date(), "is_holiday": pl.Int8()},
    )
    doy = pl.col("delivery_date").dt.ordinal_day()
    return t.join(hol, on="delivery_date").with_columns(
        pl.col("delivery_date").dt.weekday().cast(pl.Int8).alias("dow"),
        (pl.col("delivery_date").dt.weekday() >= 6).cast(pl.Int8).alias("is_weekend"),
        pl.col("delivery_date").dt.month().cast(pl.Int8).alias("month"),
        (doy * (2 * math.pi / 365.25)).sin().alias("doy_sin"),
        (doy * (2 * math.pi / 365.25)).cos().alias("doy_cos"),
        (pl.col("block") * (2 * math.pi / 96)).sin().alias("block_sin"),
        (pl.col("block") * (2 * math.pi / 96)).cos().alias("block_cos"),
    )


def _complete_days(p: pl.DataFrame) -> pl.DataFrame:
    """Keep only delivery dates for which all 96 blocks are available."""
    full = p.group_by("delivery_date").len().filter(pl.col("len") == 96).select("delivery_date")
    return p.join(full, on="delivery_date")


def _price_recent(t: pl.DataFrame, p: pl.DataFrame, caps: pl.DataFrame, m: str) -> pl.DataFrame:
    """Lags counted back from the latest fully available delivery date of market `m`."""
    name = m.lower()
    p = _complete_days(p.filter(pl.col("market") == m))
    if p.is_empty():
        return t
    latest = p["delivery_date"].max()
    assert isinstance(latest, date)
    for k in LAGS:
        day = latest - timedelta(days=k - 1)
        lag = p.filter(pl.col("delivery_date") == day).select(
            "block", pl.col("price").alias(f"{name}_lag{k}")
        )
        t = t.join(lag, on="block", how="left")
    # seasonal-naive reference: same block on the most recent available day that has the
    # target's weekday (the last 7 available days hold each weekday exactly once)
    same_weekday = p.filter(pl.col("delivery_date") > latest - timedelta(days=7)).select(
        "block",
        pl.col("delivery_date").dt.weekday().alias("_wd"),
        pl.col("price").alias(f"{name}_naive_same_weekday"),
    )
    t = (
        t.with_columns(pl.col("delivery_date").dt.weekday().alias("_wd"))
        .join(same_weekday, on=["block", "_wd"], how="left")
        .drop("_wd")
    )
    last7 = p.filter(pl.col("delivery_date") > latest - timedelta(days=7))
    cap = caps.filter(pl.col("market") == m)
    with_cap = last7.join(cap, on="market").filter(
        (pl.col("delivery_date") >= pl.col("valid_from"))
        & (pl.col("delivery_date") <= pl.col("valid_to"))
    )
    at_cap = (with_cap["price"] >= with_cap["cap"] - 0.5).mean() if with_cap.height else None
    by_block = last7.group_by("block").agg(
        pl.col("price").mean().alias(f"{name}_mean7"),
        pl.col("price").max().alias(f"{name}_max7"),
        pl.col("unconstrained_mw").mean().alias(f"{name}_mcv_mean7"),
        (pl.col("purchase_bid_mw") / pl.col("sell_bid_mw"))
        .filter(pl.col("sell_bid_mw") > 0)
        .mean()
        .alias(f"{name}_bid_ratio7"),
    )
    last_day = p.filter(pl.col("delivery_date") == latest)["price"]
    return t.join(by_block, on="block", how="left").with_columns(
        (pl.col("delivery_date") - pl.lit(latest)).dt.total_days().alias(f"{name}_age_days"),
        pl.lit(last_day.mean()).alias(f"{name}_day_mean"),
        pl.lit(last_day.max()).alias(f"{name}_day_max"),
        pl.lit(last_day.min()).alias(f"{name}_day_min"),
        pl.lit(at_cap).alias(f"{name}_cap_share7"),
    )


def _price_seasonal(t: pl.DataFrame, p: pl.DataFrame, m: str) -> pl.DataFrame:
    """Levels that stay meaningful months ahead: last 28 days by day type, and last year."""
    name = m.lower()
    p = _complete_days(p.filter(pl.col("market") == m))
    if p.is_empty():
        return t
    latest = p["delivery_date"].max()
    assert isinstance(latest, date)
    p = p.with_columns(
        (pl.col("delivery_date").dt.weekday() >= 6).cast(pl.Int8).alias("is_weekend")
    )
    recent = (
        p.filter(pl.col("delivery_date") > latest - timedelta(days=28))
        .group_by("block", "is_weekend")
        .agg(pl.col("price").mean().alias(f"{name}_mean28_daytype"))
    )
    year = p.filter(pl.col("delivery_date") > latest - timedelta(days=365))
    prev = p.filter(
        (pl.col("delivery_date") > latest - timedelta(days=730))
        & (pl.col("delivery_date") <= latest - timedelta(days=365))
    )
    # year-on-year change in level, only when both years are fully available
    yoy = None
    if year["delivery_date"].n_unique() >= 360 and prev["delivery_date"].n_unique() >= 360:
        yoy = year["price"].mean() / prev["price"].mean()  # type: ignore[operator]
    t = t.join(recent, on=["block", "is_weekend"], how="left").with_columns(
        pl.lit(year["price"].mean()).alias(f"{name}_mean365"),
        pl.lit(year["delivery_date"].n_unique()).alias(f"{name}_days_in_365"),
        pl.lit(yoy, dtype=pl.Float64).alias(f"{name}_yoy_ratio"),
    )
    # same calendar month one year before the target, same block
    prior = (
        p.with_columns(
            (pl.col("delivery_date").dt.year() + 1).alias("ty"),
            pl.col("delivery_date").dt.month().alias("tm"),
        )
        .group_by("ty", "tm", "block")
        .agg(
            pl.col("price").mean().alias(f"{name}_same_month_last_year"),
            pl.col("delivery_date").n_unique().alias("_n"),
            pl.col("delivery_date").first().dt.month_end().dt.day().alias("_days"),
        )
        .filter(pl.col("_n") == pl.col("_days"))  # the whole month must be available
        .drop("_n", "_days")
    )
    return (
        t.with_columns(
            pl.col("delivery_date").dt.year().alias("ty"),
            pl.col("delivery_date").dt.month().alias("tm"),
        )
        .join(prior, on=["ty", "tm", "block"], how="left")
        .drop("ty", "tm")
    )


def _rtm_recent(t: pl.DataFrame, p: pl.DataFrame) -> pl.DataFrame:
    r = p.filter(pl.col("market") == "RTM").sort("delivery_date", "block")
    if r.is_empty():
        return t
    last96 = r.tail(96)
    # a day with missing blocks makes the last 96 rows span a block twice: keep the newest
    same_block = last96.unique("block", keep="last").select(
        "block", pl.col("price").alias("rtm_same_block_latest")
    )
    return t.join(same_block, on="block", how="left").with_columns(
        pl.lit(last96["price"].mean()).alias("rtm_mean_last96"),
        pl.lit(last96["price"].max()).alias("rtm_max_last96"),
    )


def _valid_hour(t: pl.DataFrame) -> pl.DataFrame:
    """Weather hours for each target block.

    IST is UTC+5:30, so blocks never start on a UTC hour boundary by accident:
    `valid_time` is the nearest UTC hour (for instantaneous values such as
    temperature); `valid_time_mean` is the end of the UTC hour that contains the
    block (hourly means such as radiation are stamped at the end of their hour).
    """
    start = (
        pl.col("delivery_date").cast(pl.Datetime("us")).dt.replace_time_zone("Asia/Kolkata")
        + pl.duration(minutes=(pl.col("block") - 1) * 15)
    ).dt.convert_time_zone("UTC")
    return t.with_columns(
        (start + pl.duration(minutes=30)).dt.truncate("1h").alias("valid_time"),
        (start.dt.truncate("1h") + pl.duration(hours=1)).alias("valid_time_mean"),
    )


MEAN_SERIES = {"rad_solar"}  # stamped at the end of the hour they average over


def _hour_col(series: str) -> str:
    return "valid_time_mean" if series in MEAN_SERIES else "valid_time"


def _weather_forecast(t: pl.DataFrame, w: pl.DataFrame) -> pl.DataFrame:
    """For each target hour, the forecast from the most recent run that was available."""
    fc = w.filter(pl.col("lead_days") > 0)
    for series in SERIES:
        col = _hour_col(series)
        hours = t.select(pl.col(col).alias("valid_time")).unique()
        best = (
            fc.filter(pl.col("series") == series)
            .join(hours, on="valid_time")
            .sort("lead_days")
            .group_by("valid_time", maintain_order=True)
            .first()
            .select(
                pl.col("valid_time").alias(col),
                pl.col("value").alias(f"{series}_fc"),
                pl.col("lead_days").alias(f"{series}_fc_lead"),
            )
        )
        t = t.join(best, on=col, how="left")
    return t


def _weather_normal(t: pl.DataFrame, w: pl.DataFrame) -> pl.DataFrame:
    """Climatology from reanalysis already available: same ISO week and hour, all past years."""
    act = w.filter(pl.col("lead_days") == 0).with_columns(
        pl.col("valid_time").dt.week().alias("_week"), pl.col("valid_time").dt.hour().alias("_hour")
    )
    norm = act.group_by("series", "_week", "_hour").agg(pl.col("value").mean())
    for series in SERIES:
        col = _hour_col(series)
        t = t.with_columns(
            pl.col(col).dt.week().alias("_week"), pl.col(col).dt.hour().alias("_hour")
        )
        s = norm.filter(pl.col("series") == series).select(
            "_week", "_hour", pl.col("value").alias(f"{series}_norm")
        )
        t = t.join(s, on=["_week", "_hour"], how="left").drop("_week", "_hour")
    return t


def _curve(t: pl.DataFrame, c: pl.DataFrame, m: str) -> pl.DataFrame:
    """Shape of the latest available clearing curve for the same block."""
    c = c.filter(pl.col("market") == m)
    if c.is_empty():
        return t
    # latest delivery date whose curve is available for all 96 blocks
    full = c.group_by("delivery_date").agg(pl.col("block").n_unique().alias("n"))
    full = full.filter(pl.col("n") == 96)
    if full.is_empty():
        return t
    c = c.filter(pl.col("delivery_date") == full["delivery_date"].max())
    supply = c.filter(pl.col("side") == "supply")
    demand = c.filter(pl.col("side") == "demand")
    feats = (
        supply.group_by("block")
        .agg(
            pl.col("cumulative_mw")
            .filter(pl.col("price_hi") <= 3000)
            .max()
            .alias("supply_le_3000"),
            pl.col("cumulative_mw")
            .filter(pl.col("price_hi") <= 5000)
            .max()
            .alias("supply_le_5000"),
            pl.col("cumulative_mw").max().alias("supply_total"),
        )
        .join(
            demand.group_by("block").agg(
                pl.col("cumulative_mw").min().alias("demand_top_step"),
                pl.col("cumulative_mw").max().alias("demand_total"),
            ),
            on="block",
        )
    )
    return t.join(feats, on="block", how="left")


def build(view: DataView, issue_time: datetime, horizon: str, market: str) -> pl.DataFrame:
    """Features for every block the horizon covers, from data available at issue_time."""
    if issue_time.tzinfo is None:
        raise ValueError("issue_time must be timezone-aware")
    if market not in ("DAM", "GDAM"):
        raise ValueError(f"no forecast target for market {market!r}")
    issue_time = issue_time.astimezone(UTC)
    spec = horizon_spec(horizon)
    groups = set(spec["groups"])
    if groups - GROUPS:
        raise ValueError(f"unknown feature groups for {horizon}: {sorted(groups - GROUPS)}")
    # The only place observations enter: everything after this is already filtered.
    # (view.caps is regulation in force on past delivery dates, not an observation.)
    p = view.prices.filter(pl.col("available_at") <= issue_time)
    w = view.weather.filter(pl.col("available_at") <= issue_time)
    c = view.curves.filter(pl.col("available_at") <= issue_time)

    t = _valid_hour(_targets(issue_time, spec, market))
    published = p.filter(pl.col("market") == market).join(t.select(KEY), on=KEY)
    if published.height:
        raise ValueError(
            f"{published.height} target blocks for {market} are already published at "
            f"{issue_time.isoformat()}: issue before the results for the first target day"
        )
    if "calendar" in groups:
        t = _calendar(t)
    else:
        t = t.with_columns(
            (pl.col("delivery_date").dt.weekday() >= 6).cast(pl.Int8).alias("is_weekend")
        )
    if "price_recent" in groups:
        for m in ("DAM", "GDAM"):
            t = _price_recent(t, p, view.caps, m)
        if {"dam_lag1", "gdam_lag1"} <= set(t.columns):
            t = t.with_columns(
                (pl.col("gdam_lag1") - pl.col("dam_lag1")).alias("gdam_dam_spread_lag1")
            )
    if "price_seasonal" in groups:
        for m in ("DAM", "GDAM"):
            t = _price_seasonal(t, p, m)
    if "rtm_recent" in groups:
        t = _rtm_recent(t, p)
    if "weather_forecast" in groups:
        t = _weather_forecast(t, w)
    if "weather_normal" in groups:
        t = _weather_normal(t, w)
    if "curve" in groups:
        t = _curve(t, c, market)
    return t.sort(KEY)


def snapshot_id(features: pl.DataFrame) -> str:
    """Content hash of a feature frame: same data, same id."""
    return hashlib.sha256(features.write_csv(float_precision=6).encode()).hexdigest()[:16]


def save_snapshot(features: pl.DataFrame, horizon: str, market: str, root: Path) -> Path:
    sid = snapshot_id(features)
    issue = features["issue_time"][0].strftime("%Y%m%dT%H%MZ")
    path = root / horizon / market / f"{issue}_{sid}.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    features.write_parquet(path)
    return path
