from datetime import UTC, datetime, timedelta

import psycopg
import pytest

from iexf.registry import registry

FIRST, LAST = datetime(2024, 1, 1, tzinfo=UTC), datetime(2024, 12, 31, tzinfo=UTC)


def add_run(
    conn,
    run_id: str,
    model: str,
    rmae: float,
    last: datetime = LAST,
    horizon: str = "day_ahead",
    issues: int = 366,
    skipped: int | None = 0,
) -> None:
    conn.execute(
        "INSERT INTO backtest_run VALUES (%s, now(), %s, 'DAM', %s, %s, %s, %s, 'abc', 'x', %s)",
        (run_id, model, horizon, FIRST, last, issues, skipped),
    )
    for metric, value in (("rmae", rmae), ("mae", 1000 * rmae)):
        conn.execute(
            "INSERT INTO backtest_metric VALUES (%s, 'all', 'all', %s, %s, 100)",
            (run_id, metric, value),
        )


def crown(conn, market: str, horizon: str, family: str, at: datetime) -> None:
    """Record `family` as champion from `at`, for tests that replay a past market.

    `registry.promote` stamps the wall-clock time; a forecast issued in a replayed past
    would not see a champion promoted today.
    """
    base = registry.latest_run(conn, market, horizon, registry.BASELINE)
    cand = registry.latest_run(conn, market, horizon, family)
    assert base is not None and cand is not None
    conn.execute(
        "INSERT INTO champion (market, horizon, family, backtest_run_id, baseline_run_id, "
        " primary_metric, value, baseline_value, reason, promoted_at) "
        "VALUES (%s,%s,%s,%s,%s,'rmae',%s,1.0,'test',%s)",
        (market, horizon, family, cand.run_id, base.run_id, cand.rmae, at),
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


def test_challenger_is_judged_against_the_champions_newest_backtest(conn) -> None:
    add_run(conn, "r1", "seasonal_naive", 1.0)
    add_run(conn, "r2", "lear", 0.95)
    registry.promote(conn, "DAM", "day_ahead", "lear")
    # a new round over the same issues: the champion improved to 0.88, the challenger got 0.90
    add_run(conn, "r3", "seasonal_naive", 1.0)
    add_run(conn, "r4", "lear", 0.88)
    add_run(conn, "r5", "lgbm", 0.90)
    with pytest.raises(registry.PromotionRefused, match="0.880"):
        registry.promote(conn, "DAM", "day_ahead", "lgbm")


def test_a_champion_that_no_longer_beats_the_baseline_is_demoted(conn) -> None:
    add_run(conn, "r6", "seasonal_naive", 1.0)
    add_run(conn, "r7", "lgbm", 0.9)
    registry.promote(conn, "DAM", "day_ahead", "lgbm")
    assert registry.demote_if_beaten(conn, "DAM", "day_ahead") is None
    add_run(conn, "r8", "seasonal_naive", 1.0)
    add_run(conn, "r9", "lgbm", 1.05)
    out = registry.demote_if_beaten(conn, "DAM", "day_ahead")
    assert out and "1.050" in out["reason"]
    champ = registry.champion(conn, "DAM", "day_ahead")
    assert champ is not None and champ["family"] == registry.BASELINE
    assert conn.execute("SELECT count(*) FROM champion").fetchone() == (2,)  # appended


def test_a_model_that_skipped_issues_is_not_promoted(conn) -> None:
    # same first and last issue, but the candidate has no forecast for some issues
    add_run(conn, "b", "seasonal_naive", 1.0)
    add_run(conn, "gappy", "lgbm", 0.5, issues=300)
    with pytest.raises(registry.PromotionRefused, match="300 of the baseline's 366"):
        registry.promote(conn, "DAM", "day_ahead", "lgbm")


def test_a_backtest_with_skipped_issues_is_not_promoted_from(conn) -> None:
    add_run(conn, "b", "seasonal_naive", 1.0, skipped=4)
    add_run(conn, "g", "lgbm", 0.5, skipped=4)
    with pytest.raises(registry.PromotionRefused, match="4 scheduled issues with no forecast"):
        registry.promote(conn, "DAM", "day_ahead", "lgbm")
    add_run(conn, "b2", "seasonal_naive", 1.0, skipped=None)  # written before it was kept
    add_run(conn, "g2", "lgbm", 0.5, skipped=None)
    assert registry.promote(conn, "DAM", "day_ahead", "lgbm")["family"] == "lgbm"


def test_champion_as_of_an_earlier_time_is_the_one_then_in_force(conn) -> None:
    add_run(conn, "b", "seasonal_naive", 1.0)
    add_run(conn, "l", "lear", 0.8)
    registry.promote(conn, "DAM", "day_ahead", "lear")
    promoted = registry.champion(conn, "DAM", "day_ahead")
    assert promoted is not None and promoted["family"] == "lear"
    before = promoted["promoted_at"] - timedelta(seconds=1)
    assert registry.champion(conn, "DAM", "day_ahead", as_of=before) is None
    at = registry.champion(conn, "DAM", "day_ahead", as_of=promoted["promoted_at"])
    assert at is not None and at["family"] == "lear"
