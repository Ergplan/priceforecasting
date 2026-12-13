from datetime import UTC, date, datetime, timedelta

import polars as pl

from iexf.backtest import compare


def _frame(bias_summer_peak: float) -> pl.DataFrame:
    rows = []
    for d in range(366):
        day = date(2024, 1, 1) + timedelta(days=d)
        for block in (10, 50, 77):
            actual = 3000.0
            err = 100.0
            if day.month in (3, 4, 5) and block == 77:
                err = bias_summer_peak
            rows.append(
                (
                    day,
                    block,
                    1,
                    actual - 400,
                    actual + err,
                    actual + 400,
                    actual + 200,
                    10000.0,
                    actual,
                )
            )
    return pl.DataFrame(
        rows,
        schema=[
            "delivery_date",
            "block",
            "lead_day",
            "q10",
            "q50",
            "q90",
            "naive",
            "cap",
            "actual",
        ],
        orient="row",
    ).with_columns(pl.lit(datetime(2024, 1, 1, tzinfo=UTC)).alias("issue_time"))


def test_seasons_cover_the_year_and_regimes_are_labelled() -> None:
    assert len(set(compare.seasons().values())) == 4
    f = compare.with_regime(_frame(100.0))
    row = f.filter(pl.col("delivery_date") == date(2024, 6, 1)).row(0, named=True)
    assert row["season"] == "monsoon" and row["day_type"] == "weekend"  # a Saturday


def test_losing_regime_is_named(monkeypatch) -> None:
    monkeypatch.setattr(compare, "MIN_REGIME_ROWS", 20)
    text = compare.compare(
        {
            "seasonal_naive": _frame(200.0).with_columns(q50=pl.col("naive")),
            "good": _frame(100.0),
            "bad": _frame(900.0),
        },
        "DAM",
        "day_ahead",
    )
    lost = text.split("## Regimes where a model loses")[1].split("## Each model")[0]
    assert "| bad | summer | weekday | evening_peak |" in lost and "| good |" not in lost
    overall = text.split("## Overall")[1].split("## By")[0]
    assert overall.index("| good |") < overall.index("| bad |")
    assert "0.500" in overall  # good: MAE 100 against the naive's 200


def test_write_reads_the_newest_run_of_each_model(conn, tmp_path) -> None:
    data = tmp_path / "data"
    data.mkdir()
    runs = [("old", "lgbm", _frame(900.0)), ("new", "lgbm", _frame(100.0))]
    runs.append(("base", "seasonal_naive", _frame(100.0)))
    for n, (run_id, model, frame) in enumerate(runs):
        frame.write_parquet(data / f"{run_id}.parquet")
        conn.execute(
            "INSERT INTO backtest_run VALUES (%s, now() + %s * interval '1 second', %s, 'DAM', "
            "'day_ahead', %s, %s, 1, 'abc', %s)",
            (
                run_id,
                n,
                model,
                datetime(2024, 1, 1, tzinfo=UTC),
                datetime(2024, 1, 1, tzinfo=UTC),
                f"{run_id}.parquet",
            ),
        )
    path = compare.write(conn, "DAM", "day_ahead", data, tmp_path / "out")
    assert path is not None and path.name == "DAM_day_ahead_comparison.md"
    text = path.read_text()
    assert "lgbm `new`" in text and "`old`" not in text and "seasonal_naive `base`" in text
    assert compare.write(conn, "GDAM", "day_ahead", data, tmp_path / "out") is None
