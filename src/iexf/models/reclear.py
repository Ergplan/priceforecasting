"""Re-clear a block from its aggregate demand and supply curves after shifting them.

The stored curves are cumulative MW by price bucket: demand willing to buy at or
above the bucket, supply offered at or below it. The market clears where supply
first reaches demand. A scenario moves demand and supply by a number of MW at
every price (a parallel shift) and the block is cleared again. Within the crossing
bucket the price is interpolated linearly, so with no shift the result is the
published MCP to within one bucket, the tolerance measured in Stage 1.
"""

from __future__ import annotations

import numpy as np
import polars as pl


def clear(
    price_hi: np.ndarray,
    demand: np.ndarray,
    supply: np.ndarray,
    demand_shift_mw: float = 0.0,
    supply_shift_mw: float = 0.0,
) -> float:
    """Clearing price (Rs/MWh) of one block. Arrays are ordered by ascending price."""
    if not (len(price_hi) == len(demand) == len(supply)) or len(price_hi) == 0:
        raise ValueError("curves must be non-empty and of equal length")
    if np.any(np.diff(price_hi) <= 0):
        raise ValueError("price buckets must be strictly ascending")
    net = np.maximum(supply + supply_shift_mw, 0.0) - np.maximum(demand + demand_shift_mw, 0.0)
    met = np.nonzero(net >= 0)[0]
    if len(met) == 0:
        return float(price_hi[-1])  # demand is not met at any price: the top of the curve
    i = int(met[0])
    if i == 0:
        return float(price_hi[0])
    lo, hi = float(price_hi[i - 1]), float(price_hi[i])
    below, above = float(net[i - 1]), float(net[i])
    return lo + (hi - lo) * (-below) / (above - below)


def clear_blocks(
    curves: pl.DataFrame, demand_shift_mw: float = 0.0, supply_shift_mw: float = 0.0
) -> pl.DataFrame:
    """Clear every block in a curve frame (market, delivery_date, block, side, price_hi,
    cumulative_mw). Returns market, delivery_date, block, price."""
    wide = (
        curves.pivot(
            "side", index=["market", "delivery_date", "block", "price_hi"], values="cumulative_mw"
        )
        .drop_nulls(["demand", "supply"])
        .sort("market", "delivery_date", "block", "price_hi")
    )
    rows = []
    for (market, day, block), part in wide.group_by(
        "market", "delivery_date", "block", maintain_order=True
    ):
        price = clear(
            part["price_hi"].to_numpy(),
            part["demand"].to_numpy(),
            part["supply"].to_numpy(),
            demand_shift_mw,
            supply_shift_mw,
        )
        rows.append((market, day, block, price))
    return pl.DataFrame(
        rows,
        schema={
            "market": pl.String(),
            "delivery_date": pl.Date(),
            "block": pl.Int32(),
            "price": pl.Float64(),
        },
        orient="row",
    )
