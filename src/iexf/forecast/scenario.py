"""Scenarios on top of the seasonal curve, and the tables behind them.

`effects` re-clears historical curves with each scenario's shifts and returns, per
season, day type and time-of-day band, the ratio of the scenario price to the
re-cleared base price. `apply` multiplies a base forecast by those ratios; where no
curves exist for a season and band the scenario is absent, not guessed.
`state_balance` is the state table behind a month; `fit_balance_price` is the
balance-to-price model, which refuses to fit on too few months.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import polars as pl
import yaml

from iexf.backtest.metrics import with_block_group
from iexf.features.build import seasons
from iexf.models import reclear

KEY = ["delivery_date", "block"]
REGIME = ["season", "day_type", "block_group"]
MIN_BALANCE_MONTHS = 24


class InsufficientData(ValueError):
    """A relationship cannot be fitted on the observations available."""


@dataclass(frozen=True)
class Scenario:
    name: str
    description: str
    demand_shift: float
    supply_shift: float


def load(path: Path) -> tuple[list[Scenario], int]:
    spec = yaml.safe_load(path.read_text())
    out = [
        Scenario(name, s["description"], float(s["demand_shift"]), float(s["supply_shift"]))
        for name, s in spec["scenarios"].items()
    ]
    base = [s for s in out if s.name == "base"]
    if len(base) != 1 or base[0].demand_shift or base[0].supply_shift:
        raise ValueError("scenarios must contain a base scenario with no shift")
    return out, int(spec["min_blocks"])


def with_regime(df: pl.DataFrame) -> pl.DataFrame:
    return with_block_group(df).with_columns(
        pl.col("delivery_date")
        .dt.month()
        .replace_strict(seasons(), return_dtype=pl.String)
        .alias("season"),
        pl.when(pl.col("delivery_date").dt.weekday() >= 6)
        .then(pl.lit("weekend"))
        .otherwise(pl.lit("weekday"))
        .alias("day_type"),
    )


def effects(
    curves: pl.DataFrame,
    prices: pl.DataFrame,
    market: str,
    scenarios: list[Scenario],
    min_blocks: int,
) -> pl.DataFrame:
    """scenario, season, day_type, block_group, ratio, blocks: price ratio to the base.

    The shift in MW for a block is the scenario share times the block's cleared
    volume. Only regimes with at least `min_blocks` re-cleared blocks are returned.
    """
    c = curves.filter(pl.col("market") == market)
    none = pl.DataFrame(
        schema={
            "scenario": pl.String(),
            "season": pl.String(),
            "day_type": pl.String(),
            "block_group": pl.String(),
            "ratio": pl.Float64(),
            "blocks": pl.UInt32(),
        }
    )
    if set(c["side"].unique()) != {"demand", "supply"}:
        return none
    volume = prices.filter(pl.col("market") == market).select(*KEY, "unconstrained_mw").drop_nulls()
    wide = (
        c.pivot("side", index=[*KEY, "price_hi"], values="cumulative_mw")
        .drop_nulls(["demand", "supply"])
        .join(volume, on=KEY, how="inner")
        .sort(*KEY, "price_hi")
    )
    rows = []
    for (day, block), part in wide.group_by(*KEY, maintain_order=True):
        p, d, s = (part[k].to_numpy() for k in ("price_hi", "demand", "supply"))
        mcv = float(part["unconstrained_mw"][0])
        base = reclear.clear(p, d, s)
        for sc in scenarios:
            price = reclear.clear(p, d, s, sc.demand_shift * mcv, sc.supply_shift * mcv)
            rows.append((sc.name, day, block, base, price))
    blocks = pl.DataFrame(
        rows,
        schema={
            "scenario": pl.String(),
            "delivery_date": pl.Date(),
            "block": pl.Int32(),
            "base": pl.Float64(),
            "price": pl.Float64(),
        },
        orient="row",
    )
    if blocks.is_empty():
        return none
    return (
        with_regime(blocks)
        .group_by("scenario", *REGIME)
        .agg(
            (pl.col("price").mean() / pl.col("base").mean()).alias("ratio"),
            pl.len().alias("blocks"),
        )
        .filter(pl.col("blocks") >= min_blocks)
        .sort("scenario", *REGIME)
    )


def apply(forecast: pl.DataFrame, effect: pl.DataFrame) -> pl.DataFrame:
    """Scenario forecasts: the base rows times each scenario's ratio for their regime.

    Rows in a regime with no measured effect are returned for the base scenario only.
    """
    q = ["q10", "q50", "q90"]
    base = with_regime(forecast)
    scen = (
        base.join(effect.filter(pl.col("scenario") != "base"), on=REGIME, how="inner")
        .with_columns((pl.col(c) * pl.col("ratio")).alias(c) for c in q)
        .drop("ratio", "blocks")
    )
    cols = [*forecast.columns, "scenario"]
    return pl.concat(
        [base.with_columns(pl.lit("base").alias("scenario")).select(cols), scen.select(cols)]
    )


BANDS = {
    "rtc": pl.lit(True),
    "solar": pl.col("block_group") == "solar",
    "peak": pl.col("block_group") == "evening_peak",
    "off_peak": pl.col("block_group").is_in(["night", "morning"]),
}


def monthly_summary(forecast: pl.DataFrame) -> pl.DataFrame:
    """Per scenario and delivery month: P10, P50, P90 averages for round-the-clock,
    solar-hour, peak and off-peak blocks, and the number of days covered."""
    df = with_block_group(forecast).with_columns(
        pl.col("delivery_date").dt.truncate("1mo").alias("month")
    )
    if "scenario" not in df.columns:
        df = df.with_columns(pl.lit("base").alias("scenario"))
    aggs = [pl.col("delivery_date").n_unique().alias("days")]
    for band, mask in BANDS.items():
        for q in ("q10", "q50", "q90"):
            aggs.append(pl.col(q).filter(mask).mean().alias(f"{band}_{q}"))
    return df.group_by("scenario", "month").agg(aggs).sort("scenario", "month")


def state_balance(state_month: pl.DataFrame) -> pl.DataFrame:
    """Per month and state: energy requirement, energy met and shortfall (MU), with an
    ALL INDIA row that is the sum of the states."""
    states = state_month.select(
        "month",
        "state",
        "region",
        "energy_req_mu",
        "energy_met_mu",
        (pl.col("energy_req_mu") - pl.col("energy_met_mu")).alias("shortfall_mu"),
    )
    total = states.group_by("month").agg(
        pl.lit("ALL INDIA").alias("state"),
        pl.lit("ALL").alias("region"),
        pl.col("energy_req_mu").sum(),
        pl.col("energy_met_mu").sum(),
        pl.col("shortfall_mu").sum(),
    )
    return pl.concat([states, total.select(states.columns)]).sort("month", "region", "state")


def fit_balance_price(state_month: pl.DataFrame, monthly_price: pl.DataFrame) -> dict:
    """Ridge of the monthly price level on national energy requirement and shortfall.

    Refuses to fit on fewer than MIN_BALANCE_MONTHS months: a relationship resting on
    a handful of points would be presented with false confidence.
    """
    national = state_balance(state_month).filter(pl.col("state") == "ALL INDIA")
    joined = national.join(monthly_price, on="month", how="inner").drop_nulls()
    if joined.height < MIN_BALANCE_MONTHS:
        raise InsufficientData(
            f"balance-to-price model needs {MIN_BALANCE_MONTHS} months of state data and "
            f"prices; {joined.height} available"
        )
    import numpy as np
    from sklearn.linear_model import Ridge

    x = joined.select("energy_req_mu", "shortfall_mu").to_numpy()
    y = joined["price"].to_numpy()
    mean, std = x.mean(axis=0), np.where(x.std(axis=0) > 0, x.std(axis=0), 1.0)
    model = Ridge(alpha=1.0).fit((x - mean) / std, y)
    return {
        "months": joined.height,
        "coef_per_sd": dict(
            zip(("energy_req_mu", "shortfall_mu"), model.coef_.tolist(), strict=True)
        ),
        "intercept": float(model.intercept_),
        "r2_in_sample": float(model.score((x - mean) / std, y)),
    }
