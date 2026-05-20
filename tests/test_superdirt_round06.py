import json

import numpy as np
import soundfile as sf

from assd.intent.expand import expand_mock
from assd.render.events import build_superdirt_events, event_manifest, write_event_manifest
from assd.render.postprocess import normalize_loudness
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


def _quiet_sine(seconds: float = 2.0, sr: int = 48000, amp: float = 0.08) -> np.ndarray:
    t = np.linspace(0, seconds, int(sr * seconds), endpoint=False)
    tone = (amp * np.sin(2 * np.pi * 220.0 * t)).astype(np.float32)
    return np.stack([tone, tone], axis=1)


def test_normalize_loudness_raises_quiet_audio_toward_target(tmp_path):
    wav = tmp_path / "quiet.wav"
    sf.write(wav, _quiet_sine(), 48000)

    details = normalize_loudness(wav, target_lufs=-14.0)
    normalized, _ = sf.read(wav)

    assert details["applied"] is True
    assert details["gain_db"] > 0
    # Loudness target must never push the true peak over the ceiling.
    assert float(np.max(np.abs(normalized))) <= 0.891 + 1e-3


def test_superdirt_engine_writes_event_manifest_and_normalizes(monkeypatch, tmp_path):
    intent = expand_mock("Sector 212 dark jungle acid 162 bpm no pads")

    def fake_assert_ready(self):
        return None

    def fake_run_superdirt_render(out_path, events, seconds, bpm=135.0, port=57120):
        sf.write(out_path, _quiet_sine(), 48000)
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
    assert float(np.max(np.abs(normalized))) <= 0.891 + 1e-3
