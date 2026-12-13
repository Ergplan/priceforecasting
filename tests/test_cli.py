import pytest

from iexf.cli import main


def test_every_documented_command_exists(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_:
        main(["--help"])
    assert exit_.value.code == 0
    text = capsys.readouterr().out
    for command in (
        "ingest",
        "features",
        "backtest",
        "train",
        "forecast",
        "cycle",
        "status",
        "daily",
        "promote",
        "compare",
    ):
        assert command in text


def test_promote_command_promotes_refuses_and_reverts(conn, monkeypatch, capsys) -> None:
    from tests.conftest import TEST_DB
    from tests.registry.test_registry import add_run

    monkeypatch.setenv("DATABASE_URL", TEST_DB)
    add_run(conn, "b", "seasonal_naive", 1.0)
    add_run(conn, "g", "lgbm", 0.7)
    add_run(conn, "l", "lear", 1.1)
    args = ["promote", "--market", "DAM", "--horizon", "day_ahead", "--family"]
    assert main([*args, "lear"]) == 1
    assert "refused: lear does not beat the seasonal naive" in capsys.readouterr().err
    assert main([*args, "lgbm"]) == 0
    assert "champion is lgbm" in capsys.readouterr().out
    revert = ["promote", "--market", "DAM", "--horizon", "day_ahead", "--revert", "test"]
    assert main(revert) == 1  # nothing earlier to go back to
    assert "no earlier champion" in capsys.readouterr().err
    add_run(conn, "e", "ensemble", 0.6)
    assert main([*args, "ensemble"]) == 0
    assert main(revert) == 0 and "champion is lgbm (revert: test)" in capsys.readouterr().out
    rows = conn.execute("SELECT family FROM champion ORDER BY id").fetchall()
    assert [r[0] for r in rows] == ["lgbm", "ensemble", "lgbm"]


def test_publish_and_raw_push_need_their_settings(conn, monkeypatch, capsys) -> None:
    from tests.conftest import TEST_DB

    monkeypatch.setenv("DATABASE_URL", TEST_DB)
    monkeypatch.delenv("PUBLISH_DATABASE_URL", raising=False)
    assert main(["publish"]) == 0
    assert "nothing published" in capsys.readouterr().out
    with pytest.raises(RuntimeError, match="BLOB_READ_WRITE_TOKEN"):
        main(["raw-push"])


def test_grid_report_command_loads_a_file(conn, monkeypatch, capsys, tmp_path) -> None:
    from pathlib import Path

    from iexf.ingest import grid_monthly
    from tests.conftest import TEST_DB

    text = (
        Path(__file__).parent / "fixtures/raw/grid-india/monthly_2026-10_supply_position.txt"
    ).read_text()
    monkeypatch.setenv("DATABASE_URL", TEST_DB)
    monkeypatch.setattr(grid_monthly, "pdf_to_text", lambda _: text)
    pdf = tmp_path / "Monthly_Report_Oct_2026_549.pdf"
    pdf.write_bytes(b"%PDF-1.7 test")
    assert main(["grid-report", str(pdf)]) == 0
    assert "state rows written: 42" in capsys.readouterr().out
    assert main(["grid-report", str(pdf)]) == 0
    assert "state rows written: 0" in capsys.readouterr().out
