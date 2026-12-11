from pathlib import Path

import pytest

from iexf.cli import main

FIXTURES = Path(__file__).parent / "fixtures" / "raw" / "iex"


def test_unbuilt_command_says_which_stage(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["ingest"]) == 2
    assert "Stage 1" in capsys.readouterr().err


def test_stage0_fixtures_hold_real_data() -> None:
    dam = (FIXTURES / "dam_snapshot_range_2022-04-01_02.html").read_text().replace('\\"', '"')
    assert '"date":"01-04-2022","period":"00:00 - 00:15"' in dam
    curve = (FIXTURES / "dam_curve_2026-12-10_0000.html").read_text().replace('\\"', '"')
    assert curve.count('"buyDemand"') == 10
