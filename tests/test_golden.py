import json

import pytest
from typer.testing import CliRunner

from assd.cli import app
from assd.config import settings
from assd.generation.strudel_generator import generate_candidate
from assd.intent.expand import expand_mock
from assd.render.strudel_bridge import BRIDGE_DIR, run_strudel_eval

_STRUDEL_INSTALLED = (BRIDGE_DIR / "node_modules" / "@strudel").exists()


@pytest.mark.skipif(not _STRUDEL_INSTALLED, reason="strudel npm packages not installed")
def test_golden_break_onsets_land_on_grid():
    """An un-swung chopped break must land exactly on the slice grid, not drift.

    (The generator adds swing on purpose, which intentionally displaces the grid;
    this golden check targets the renderer/bridge timing invariant directly.)
    """
    code = 's("amen*8").slice(8, "0 1 2 3 4 5 6 7")'
    timeline = run_strudel_eval(code, bpm=160, cycles=1)

    bar_seconds = 1.0 / timeline["cps"]
    amen = [e for e in timeline["events"] if e["controls"].get("s") == "amen"]
    assert len(amen) == 8

    step = bar_seconds / 8
    for event in amen:
        ratio = event["time_seconds"] / step
        assert abs(ratio - round(ratio)) < 1e-6


def test_golden_generate_select_picks_a_candidate(tmp_path, monkeypatch):
    """End-to-end: generate -> analyze -> fit -> select must rank and choose one."""
    monkeypatch.setattr(settings, "db_path", tmp_path / "assd.sqlite")
    monkeypatch.setattr(settings, "render_root", tmp_path / "renders")
    runner = CliRunner()

    gen = runner.invoke(
        app,
        ["generate", "dark jungle amen 162 bpm", "--variants", "3", "--render", "--analyze", "--engine", "placeholder"],
    )
    assert gen.exit_code == 0, gen.stdout
    manifest = json.loads(gen.stdout)
    assert manifest["selected"] in {1, 2, 3}
    assert sorted(manifest["ranking"]) == [1, 2, 3]
    for candidate in manifest["candidates"]:
        fit = candidate["fit"]
        assert 0.0 <= fit["overall"] <= 1.0
        assert set(fit["dimensions"]) == {"tempo", "loudness", "sub", "brightness", "harshness"}

    sel = runner.invoke(app, ["select", manifest["generation_id"], "--top", "3"])
    assert sel.exit_code == 0
    assert "#1 candidate" in sel.stdout
