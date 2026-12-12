from datetime import UTC, datetime

import psycopg
import pytest

from iexf.registry import registry

FIRST, LAST = datetime(2024, 1, 1, tzinfo=UTC), datetime(2024, 12, 31, tzinfo=UTC)


def add_run(
    conn, run_id: str, model: str, rmae: float, last: datetime = LAST, horizon: str = "day_ahead"
) -> None:
    conn.execute(
        "INSERT INTO backtest_run VALUES (%s, now(), %s, 'DAM', %s, %s, %s, 366, 'abc', 'x')",
        (run_id, model, horizon, FIRST, last),
    )
    for metric, value in (("rmae", rmae), ("mae", 1000 * rmae)):
        conn.execute(
            "INSERT INTO backtest_metric VALUES (%s, 'all', 'all', %s, %s, 100)",
            (run_id, metric, value),
        )


def test_promotion_refuses_a_model_that_loses_to_the_baseline(conn) -> None:
    add_run(conn, "b", "seasonal_naive", 1.0)
    add_run(conn, "worse", "lear", 1.04)
    with pytest.raises(registry.PromotionRefused, match="does not beat the seasonal naive"):
        registry.promote(conn, "DAM", "day_ahead", "lear")
    assert registry.champion(conn, "DAM", "day_ahead") is None


def test_promotion_needs_runs_over_the_same_issues(conn) -> None:
    add_run(conn, "b", "seasonal_naive", 1.0)
    add_run(conn, "short", "lgbm", 0.5, last=datetime(2024, 6, 30, tzinfo=UTC))
    with pytest.raises(registry.PromotionRefused, match="same issues"):
        registry.promote(conn, "DAM", "day_ahead", "lgbm")
    with pytest.raises(registry.PromotionRefused, match="no backtest of lear"):
        registry.promote(conn, "DAM", "day_ahead", "lear")
    with pytest.raises(registry.PromotionRefused, match="no baseline"):
        registry.promote(conn, "DAM", "week_ahead", "lgbm")


def test_champion_must_be_beaten_and_promotion_is_logged_and_reversible(conn) -> None:
    add_run(conn, "b", "seasonal_naive", 1.0)
    add_run(conn, "l", "lear", 0.8)
    add_run(conn, "g", "lgbm", 0.6)
    add_run(conn, "e", "ensemble", 0.7)
    registry.promote(conn, "DAM", "day_ahead", "lear")
    registry.promote(conn, "DAM", "day_ahead", "lgbm")
    with pytest.raises(registry.PromotionRefused, match="does not beat the champion"):
        registry.promote(conn, "DAM", "day_ahead", "ensemble")
    champ = registry.champion(conn, "DAM", "day_ahead")
    assert champ and champ["family"] == "lgbm" and "previous champion lear" in champ["reason"]
    registry.revert(conn, "DAM", "day_ahead", "test")
    champ = registry.champion(conn, "DAM", "day_ahead")
    assert champ and champ["family"] == "lear"
    assert conn.execute("SELECT count(*) FROM champion").fetchone() == (3,)
    with pytest.raises(psycopg.errors.RaiseException, match="immutable"):
        conn.execute("DELETE FROM champion")
    with pytest.raises(psycopg.errors.RaiseException, match="immutable"):
        conn.execute("UPDATE champion SET family = 'x'")
