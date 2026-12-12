import pytest

from iexf.cli import main


def test_unbuilt_command_says_which_stage(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["features"]) == 2
    assert "Stage 2" in capsys.readouterr().err
