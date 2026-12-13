"""Error bands of the long-horizon models from replayed past forecasts."""

from datetime import datetime, timedelta

import numpy as np
import polars as pl

from iexf.ingest.iex import IST
from iexf.models.common import error_bands

START = datetime(2024, 1, 1, 9, tzinfo=IST)


def _scored(drift: float, issues: int = 20, per_issue: int = 400) -> pl.DataFrame:
    """Errors with unit spread around a centre that moves by `drift` per issue."""
    rng = np.random.default_rng(5)
    rows = []
    for i in range(issues):
        for lead_month in (0, 6):
            for group in ("solar", "night"):
                r = rng.normal(drift * i, 1.0, per_issue)
                rows.append(
                    pl.DataFrame(
                        {
                            "issue_time": [START + timedelta(days=15 * i)] * per_issue,
                            "lead_month": [lead_month] * per_issue,
                            "block_group": [group] * per_issue,
                            "_r": r,
                        }
                    )
                )
    return pl.concat(rows)


def test_steady_errors_give_their_own_quantiles() -> None:
    bands, overall = error_bands(_scored(0.0))
    assert bands.height == 4
    assert (bands["r10"] + 1.28).abs().max() < 0.12  # type: ignore[operator]
    assert (bands["r90"] - 1.28).abs().max() < 0.12  # type: ignore[operator]
    assert abs(overall[0] + 1.28) < 0.1 and abs(overall[1] - 1.28) < 0.1


def test_errors_that_move_between_issues_widen_the_band() -> None:
    scored = _scored(0.15)
    bands, overall = error_bands(scored)
    plain = scored.group_by("lead_month", "block_group").agg(
        pl.col("_r").quantile(0.1).alias("p10"), pl.col("_r").quantile(0.9).alias("p90")
    )
    both = bands.join(plain, on=["lead_month", "block_group"])
    assert (both["r10"] < both["p10"] - 0.3).all() and (both["r90"] > both["p90"] + 0.3).all()
    assert overall[1] - overall[0] > float(
        scored["_r"].quantile(0.9) - scored["_r"].quantile(0.1)  # type: ignore[operator]
    )


def test_band_is_never_narrower_than_the_quantiles() -> None:
    # newer issues with smaller errors than older ones must not shrink the band
    scored = _scored(0.0).with_columns(
        pl.when(pl.col("issue_time") > START + timedelta(days=150))
        .then(pl.col("_r") * 0.2)
        .otherwise(pl.col("_r"))
        .alias("_r")
    )
    bands, _ = error_bands(scored)
    plain = scored.group_by("lead_month", "block_group").agg(
        pl.col("_r").quantile(0.1).alias("p10"), pl.col("_r").quantile(0.9).alias("p90")
    )
    both = bands.join(plain, on=["lead_month", "block_group"])
    assert (both["r10"] <= both["p10"] + 1e-12).all()
    assert (both["r90"] >= both["p90"] - 1e-12).all()


def test_small_groups_fall_back_to_the_pooled_band() -> None:
    few = _scored(0.0, issues=2, per_issue=50)
    bands, overall = error_bands(few)
    assert bands.is_empty() and overall[0] < 0 < overall[1]
