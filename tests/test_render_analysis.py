from assd.intent.expand import expand_mock
from assd.generation.strudel_generator import generate_candidate
from assd.render.placeholder import render_placeholder
from assd.analysis.metrics import analyze_wav

def test_placeholder_render_and_analysis(tmp_path):
    intent=expand_mock("dark jungle acid 162 bpm")
    code=generate_candidate(intent, [], 1)
    wav=render_placeholder(intent, code, tmp_path/'candidate.wav')
    assert wav.exists()
    metrics=analyze_wav(wav)
    assert metrics['duration_sec'] > 1
    assert metrics['sample_rate'] == 48000
    assert 'sub_energy_ratio' in metrics
