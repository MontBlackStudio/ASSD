import json

import numpy as np
import soundfile as sf

from assd.intent.expand import expand_mock
from assd.render.events import build_superdirt_events, event_manifest, write_event_manifest
from assd.render.postprocess import normalize_peak
from assd.render.smoke import SmokeResult
from assd.render.superdirt import SuperDirtRenderEngine


def test_event_manifest_serializes_inspectable_candidate_timeline(tmp_path):
    intent = expand_mock("Sector 212 dark jungle acid 162 bpm no pads")
    events = build_superdirt_events(intent, "candidate one", variant_index=1)

    path = write_event_manifest(tmp_path / "candidate_01.events.json", intent, events, variant_index=1)
    data = json.loads(path.read_text())

    assert data["variant_index"] == 1
    assert data["bpm"] == 162
    assert data["event_count"] == len(events)
    assert data["duration_seconds"] > 0
    assert data["sample_counts"]["bd"] >= 1
    assert data["events"][0]["time_seconds"] >= 0
    assert {"time_seconds", "sample", "orbit", "gain", "speed"}.issubset(data["events"][0])


def test_candidate_variants_have_distinct_break_source_or_timing_profile():
    intent = expand_mock("Sector 212 dark jungle acid 162 bpm no pads")
    signatures = []

    for idx in [1, 2, 3]:
        events = build_superdirt_events(intent, f"candidate {idx}", variant_index=idx)
        manifest = event_manifest(intent, events, variant_index=idx)
        signatures.append((
            tuple(sorted(manifest["sample_counts"].items())),
            tuple(round(event["time_seconds"], 3) for event in manifest["events"][:20]),
        ))

    assert len(set(signatures)) == 3


def test_normalize_peak_raises_quiet_audio_to_target(tmp_path):
    wav = tmp_path / "quiet.wav"
    data = np.ones((48000, 2), dtype=np.float32) * 0.01
    sf.write(wav, data, 48000)

    details = normalize_peak(wav, target_peak=0.35)
    normalized, _ = sf.read(wav)

    assert details["applied"] is True
    assert 0.34 <= float(np.max(np.abs(normalized))) <= 0.36
    assert details["gain_multiplier"] > 10


def test_superdirt_engine_writes_event_manifest_and_normalizes(monkeypatch, tmp_path):
    intent = expand_mock("Sector 212 dark jungle acid 162 bpm no pads")

    def fake_assert_ready(self):
        return None

    def fake_run_superdirt_render(out_path, events, seconds, port=57120):
        data = np.ones((48000, 2), dtype=np.float32) * 0.01
        sf.write(out_path, data, 48000)
        return SmokeResult(out_path, "fake", seconds, jack_started=False)

    monkeypatch.setattr(SuperDirtRenderEngine, "assert_ready", fake_assert_ready)
    monkeypatch.setattr("assd.render.superdirt.run_superdirt_render", fake_run_superdirt_render)

    wav = tmp_path / "candidate_02.wav"
    result = SuperDirtRenderEngine().render(intent, "candidate two", wav)
    manifest_path = tmp_path / "candidate_02.events.json"
    normalized, _ = sf.read(wav)

    assert manifest_path.exists()
    assert result.details["event_manifest_path"] == str(manifest_path)
    assert result.details["normalization"]["applied"] is True
    assert 0.89 <= float(np.max(np.abs(normalized))) <= 0.91
