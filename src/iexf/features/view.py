"""In-memory copy of the stored data, each row carrying when it became available."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import polars as pl
import psycopg

from iexf.ingest.weather import load_points

SERIES = {  # feature name -> (point group, variable)
    "temp_load": ("load", "temperature_2m"),
    "rh_load": ("load", "relative_humidity_2m"),
    "rad_solar": ("solar", "shortwave_radiation"),
    "wind_100m": ("wind", "wind_speed_100m"),
}


def _frame(conn: psycopg.Connection, sql: str, schema: dict[str, pl.DataType]) -> pl.DataFrame:
    cur = conn.execute(sql)  # type: ignore[arg-type]
    return pl.DataFrame(cur.fetchall(), schema=schema, orient="row")


@dataclass(frozen=True)
class DataView:
    """Everything features may read. `features.build` filters it by available_at."""

    prices: pl.DataFrame  # market, delivery_date, block, price, unconstrained_mw,
    #                       purchase_bid_mw, sell_bid_mw, available_at
    weather: pl.DataFrame  # series, valid_time, lead_days, value, available_at
    curves: pl.DataFrame  # market, delivery_date, block, side, price_hi, cumulative_mw,
    #                       available_at
    caps: pl.DataFrame  # market, valid_from, valid_to, cap, floor

    @classmethod
    def load(cls, conn: psycopg.Connection, points_file: Path) -> DataView:
        ts = pl.Datetime("us", "UTC")
        prices = _frame(
            conn,
            "SELECT market, delivery_date, block::int, price_rs_mwh::float8, "
            "unconstrained_mw::float8, purchase_bid_mw::float8, sell_bid_mw::float8, "
            "available_at FROM price_actual WHERE area = 'ALL'",
            {
                "market": pl.String(),
                "delivery_date": pl.Date(),
                "block": pl.Int32(),
                "price": pl.Float64(),
                "unconstrained_mw": pl.Float64(),
                "purchase_bid_mw": pl.Float64(),
                "sell_bid_mw": pl.Float64(),
                "available_at": ts,
            },
        )
        raw_weather = _frame(
            conn,
            "SELECT point, variable, valid_time, lead_days::int, value::float8, available_at "
            "FROM weather",
            {
                "point": pl.String(),
                "variable": pl.String(),
                "valid_time": ts,
                "lead_days": pl.Int32(),
                "value": pl.Float64(),
                "available_at": ts,
            },
        )
        curves = _frame(
            conn,
            "SELECT market, delivery_date, block::int, side, price_rs_mwh::float8, "
            "cumulative_mw::float8, available_at FROM clearing_curve",
            {
                "market": pl.String(),
                "delivery_date": pl.Date(),
                "block": pl.Int32(),
                "side": pl.String(),
                "price_hi": pl.Float64(),
                "cumulative_mw": pl.Float64(),
                "available_at": ts,
            },
        )
        caps = _frame(
            conn,
            "SELECT market, valid_from, coalesce(valid_to, '9999-12-31'), cap::float8, "
            "floor::float8 FROM market_rule",
            {
                "market": pl.String(),
                "valid_from": pl.Date(),
                "valid_to": pl.Date(),
                "cap": pl.Float64(),
                "floor": pl.Float64(),
            },
        )
        return cls(prices, aggregate_weather(raw_weather, points_file), curves, caps)


def aggregate_weather(raw_weather: pl.DataFrame, points_file: Path) -> pl.DataFrame:
    """Weighted mean across each group's points.

    A value exists only when every point of the group has one (no silent re-weighting
    over a subset), and it is available when its last point is.
    """
    points, _ = load_points(points_file)
    weights = pl.DataFrame(
        [(p.name, p.group, p.weight) for p in points],
        schema={"point": pl.String(), "grp": pl.String(), "weight": pl.Float64()},
        orient="row",
    )
    names = pl.DataFrame(
        [(name, g, v) for name, (g, v) in SERIES.items()],
        schema={"series": pl.String(), "grp": pl.String(), "variable": pl.String()},
        orient="row",
    )
    return (
        raw_weather.join(weights, on="point")
        .join(names, on=["grp", "variable"])
        .group_by("series", "valid_time", "lead_days")
        .agg(
            ((pl.col("value") * pl.col("weight")).sum() / pl.col("weight").sum()).alias("value"),
            pl.col("available_at").max(),
            pl.len().alias("_n"),
            pl.col("grp").first(),
        )
        .join(weights.group_by("grp").agg(pl.len().alias("_expected")), on="grp")
        .filter(pl.col("_n") == pl.col("_expected"))
        .drop("_n", "_expected", "grp")
    )
