import json
from pathlib import Path

from typer.testing import CliRunner

from assd.cli import app
from assd.intent.expand import expand_mock
from assd.render.events import build_superdirt_events, event_manifest, recipe_weights, write_event_manifest


def test_recipe_weights_expose_named_pattern_grammar():
    intent = expand_mock("Sector 212 dark jungle acid 162 bpm no pads")

    weights = recipe_weights(intent)

    assert weights["amen_pressure"] > 0.7
    assert weights["submerged_bass"] > 0.6
    assert weights["acid_signal"] > 0.4
    assert weights["radio_fog"] < 0.25
    assert "industrial_skeleton" in weights


def test_event_manifest_persists_recipe_metadata(tmp_path):
    intent = expand_mock("Sector 212 dark jungle acid 162 bpm no pads")
    events = build_superdirt_events(intent, "candidate one", variant_index=1)

    data = event_manifest(intent, events, variant_index=1)
    path = write_event_manifest(tmp_path / "candidate_01.events.json", intent, events, variant_index=1)
    saved = json.loads(path.read_text())

    assert data["recipes"]["amen_pressure"] > 0
    assert saved["recipes"] == data["recipes"]


def test_inspect_events_cli_prints_candidate_summaries(tmp_path, monkeypatch):
    root = tmp_path / "renders"
    gen = root / "gen_demo"
    gen.mkdir(parents=True)
    intent = expand_mock("Sector 212 dark jungle acid 162 bpm no pads")
    for idx in [1, 2]:
        events = build_superdirt_events(intent, f"candidate {idx}", variant_index=idx)
        write_event_manifest(gen / f"candidate_{idx:02d}.events.json", intent, events, variant_index=idx)

    monkeypatch.setattr("assd.cli.settings.render_root", root)
    result = CliRunner().invoke(app, ["inspect-events", "gen_demo"])

    assert result.exit_code == 0
    assert "candidate 1" in result.output
    assert "events=" in result.output
    assert "recipes=" in result.output
    assert "amen_pressure" in result.output
