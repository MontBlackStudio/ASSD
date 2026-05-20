from assd.analysis.fit import rank_candidates, score_fit, tempo_fit
from assd.intent.expand import expand_mock


def test_tempo_fit_is_octave_aware():
    assert tempo_fit(162, 162) == 1.0
    # Half/double tempo (common onset-tracker octave error) still scores perfect.
    assert tempo_fit(81, 162) == 1.0
    assert tempo_fit(324, 162) == 1.0
    # A genuinely wrong tempo scores low.
    assert tempo_fit(110, 162) < 0.5


def test_on_target_analysis_beats_off_target():
    intent = expand_mock("Sector 212 dark jungle, submerged acid, 162 bpm")
    target = intent.spectral_target

    on_target = {
        "estimated_bpm": 162,
        "lufs": -14.0,
        "sub_energy_ratio": 0.1 + 0.45 * target.sub_energy,
        "spectral_centroid_mean": target.brightness * 4000.0,
        "harshness_proxy": target.harshness * 0.05,
    }
    off_target = {
        "estimated_bpm": 110,
        "lufs": -28.0,
        "sub_energy_ratio": 0.0,
        "spectral_centroid_mean": 3800.0,  # bright, festival-ish
        "harshness_proxy": 0.4,
    }

    good = score_fit(intent, on_target)
    bad = score_fit(intent, off_target)
    assert good["overall"] > bad["overall"]
    assert good["overall"] >= 0.6 and good["on_target"] is True
    assert bad["on_target"] is False
    assert set(good["dimensions"]) == {"tempo", "loudness", "sub", "brightness", "harshness"}


def test_rank_candidates_orders_best_first():
    ranked = rank_candidates([(1, {"overall": 0.4}), (2, {"overall": 0.9}), (3, {"overall": 0.6})])
    assert [idx for idx, _ in ranked] == [2, 3, 1]
