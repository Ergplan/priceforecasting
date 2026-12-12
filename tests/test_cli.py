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
