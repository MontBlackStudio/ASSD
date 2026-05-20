import numpy as np
import soundfile as sf

from assd.intent.expand import expand_mock
from assd.render.smoke import SmokeResult
from assd.render.superdirt import SuperDirtRenderEngine


def test_superdirt_engine_renders_candidate_through_event_sequence(monkeypatch, tmp_path):
    intent = expand_mock("Sector 212 dark jungle acid 162 bpm")
    captured = {}

    def fake_assert_ready(self):
        captured["ready"] = True

    def fake_run_superdirt_render(out_path, events, seconds, bpm=135.0, port=57120):
        captured["out_path"] = out_path
        captured["bpm"] = bpm
        captured["events"] = events
        captured["seconds"] = seconds
        data = np.ones((48000, 2), dtype=np.float32) * 0.02
        sf.write(out_path, data, 48000)
        return SmokeResult(out_path, "fake log", seconds, jack_started=False)

    monkeypatch.setattr(SuperDirtRenderEngine, "assert_ready", fake_assert_ready)
    monkeypatch.setattr("assd.render.superdirt.run_superdirt_render", fake_run_superdirt_render)

    result = SuperDirtRenderEngine().render(intent, "candidate code", tmp_path / "candidate_02.wav")

    assert captured["ready"] is True
    assert result.wav_path == tmp_path / "candidate_02.wav"
    assert result.engine == "superdirt"
    assert result.details["adapter"] == "constrained-superdirt-events"
    assert result.details["event_count"] == len(captured["events"])
    assert result.details["variant_index"] == 2
    assert captured["seconds"] > 0
    assert any(event.sample == "bd" for event in captured["events"])
