from datetime import datetime, timedelta

import polars as pl
import psycopg
import pytest

from iexf.features import DataView
from iexf.forecast import issue as fc
from iexf.ingest.iex import IST
from iexf.registry import registry
from tests.features.test_build import CAPS, POINTS, T, _curves, _prices, _weather, aggregate_weather
from tests.registry.test_registry import add_run


@pytest.fixture(autouse=True)
def sparse_weather_is_normal_here(monkeypatch) -> None:
    # the synthetic weather covers a third of the target hours
    monkeypatch.setattr(fc, "WEATHER_MIN_SHARE", 0.2)


@pytest.fixture(scope="module")
def view() -> DataView:
    return DataView(_prices(), aggregate_weather(_weather(), POINTS), _curves(), CAPS)


def _rows(conn) -> pl.DataFrame:
    return pl.DataFrame(
        conn.execute(
            "SELECT delivery_date, block, quantile::float8, value::float8, model_version, "
            "degraded_flag FROM forecast ORDER BY 1, 2, 3"
        ).fetchall(),
        schema=["delivery_date", "block", "quantile", "value", "model_version", "degraded"],
        orient="row",
    )


def test_issue_from_the_champion_is_bounded_ordered_and_append_only(conn, view, tmp_path) -> None:
    add_run(conn, "b", "seasonal_naive", 1.0)
    add_run(conn, "g", "lgbm", 0.6)
    registry.promote(conn, "DAM", "day_ahead", "lgbm")
    for family in ("seasonal_naive", "lgbm"):
        fc.train(conn, view, "DAM", "day_ahead", family, T, tmp_path, train_days=60)
    out = fc.issue(conn, view, "DAM", "day_ahead", T, tmp_path, tmp_path / "snap")
    assert out["blocks"] == 96 and out["rows"] == 288 and out["missing"] == 0
    assert out["family"] == "lgbm" and not out["degraded"], out["reasons"]
    rows = _rows(conn)
    assert rows["model_version"].n_unique() == 1 and "lgbm" in rows["model_version"][0]
    assert rows["delivery_date"].unique().to_list() == [T.date() + timedelta(days=1)]
    assert rows["value"].min() >= 0 and rows["value"].max() <= 10000  # type: ignore[operator]
    wide = rows.pivot("quantile", index=["delivery_date", "block"], values="value")
    assert (wide["0.1"] <= wide["0.5"]).all() and (wide["0.5"] <= wide["0.9"]).all()
    assert list((tmp_path / "snap").rglob("*.parquet"))

    with pytest.raises(psycopg.errors.RaiseException, match="immutable"):
        conn.execute("UPDATE forecast SET value = 1")
    with pytest.raises(psycopg.errors.RaiseException, match="immutable"):
        conn.execute("DELETE FROM forecast")
    with pytest.raises(psycopg.errors.RaiseException, match="immutable"):
        conn.execute("TRUNCATE forecast")
    with pytest.raises(psycopg.errors.UniqueViolation):  # the same issue is never overwritten
        fc.issue(conn, view, "DAM", "day_ahead", T, tmp_path)
    later = T + timedelta(minutes=5)
    assert fc.issue(conn, view, "DAM", "day_ahead", later, tmp_path)["rows"] == 288
    assert conn.execute("SELECT count(*) FROM forecast").fetchone() == (576,)


def test_training_is_deterministic(conn, view, tmp_path) -> None:
    a = fc.train(conn, view, "DAM", "day_ahead", "lgbm", T, tmp_path / "a", train_days=60)
    b = fc.train(conn, view, "DAM", "day_ahead", "lgbm", T, tmp_path / "b", train_days=60)
    assert a == b  # the id carries a digest of the fitted model
    row = conn.execute(
        "SELECT train_rows, train_to, metrics ? 'gain_share', feature_set_hash "
        "FROM model_version WHERE id = %s",
        (a,),
    ).fetchone()
    assert row[0] > 5000 and row[1] == T.date() and row[2] and len(row[3]) == 16


def test_without_a_champion_the_baseline_is_issued_and_flagged(conn, view, tmp_path) -> None:
    fc.train(conn, view, "GDAM", "week_ahead", "seasonal_naive", T, tmp_path, train_days=30)
    out = fc.issue(conn, view, "GDAM", "week_ahead", T, tmp_path)
    assert out["family"] == "seasonal_naive" and out["degraded"]
    assert out["blocks"] == 7 * 96 and "no champion" in out["reasons"][0]
    assert _rows(conn)["degraded"].all()


def test_untrained_champion_falls_back_to_the_baseline(conn, view, tmp_path) -> None:
    add_run(conn, "b", "seasonal_naive", 1.0)
    add_run(conn, "g", "lgbm", 0.6)
    registry.promote(conn, "DAM", "day_ahead", "lgbm")
    fc.train(conn, view, "DAM", "day_ahead", "seasonal_naive", T, tmp_path, train_days=30)
    out = fc.issue(conn, view, "DAM", "day_ahead", T, tmp_path)
    assert out["degraded"] and out["blocks"] == 96
    assert any("no trained lgbm" in r for r in out["reasons"])
    assert _rows(conn)["model_version"].str.contains("seasonal_naive").all()
    # with nothing trained at all, nothing is issued and nothing is invented
    empty = fc.issue(conn, view, "GDAM", "day_ahead", T, tmp_path)
    assert empty["rows"] == 0 and empty["missing"] == 96


def test_a_model_trained_after_the_issue_time_is_not_used(conn, view, tmp_path) -> None:
    late = datetime(2024, 6, 16, 9, 0, tzinfo=IST)
    fc.train(conn, view, "DAM", "day_ahead", "seasonal_naive", late, tmp_path, train_days=30)
    out = fc.issue(conn, view, "DAM", "day_ahead", T, tmp_path)
    assert out["rows"] == 0


def test_missing_weather_forecast_marks_the_issue_degraded(
    conn, view, tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr(fc, "WEATHER_MIN_SHARE", 0.5)
    add_run(conn, "b", "seasonal_naive", 1.0)
    add_run(conn, "g", "lgbm", 0.6)
    registry.promote(conn, "DAM", "day_ahead", "lgbm")
    for family in ("seasonal_naive", "lgbm"):
        fc.train(conn, view, "DAM", "day_ahead", family, T, tmp_path, train_days=60)
    out = fc.issue(conn, view, "DAM", "day_ahead", T, tmp_path)
    assert out["degraded"] and out["reasons"] == ["weather forecast missing for most target blocks"]
    assert out["blocks"] == 96 and _rows(conn)["degraded"].all()
