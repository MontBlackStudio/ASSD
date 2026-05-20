from __future__ import annotations

from assd.intent.schema import Intent

# Heuristic mappings from intent knobs (0..1) to expected measured values, plus
# the tolerance band used to turn an error into a 0..1 closeness. These are
# intentionally transparent: the goal is a consistent, monotonic ranking of
# candidates for the SAME intent (auto-selection), not absolute calibration.
WEIGHTS = {
    "tempo": 0.30,
    "loudness": 0.15,
    "sub": 0.25,
    "brightness": 0.18,
    "harshness": 0.12,
}
TARGET_LUFS = -14.0


def _closeness(measured: float, expected: float, scale: float) -> float:
    return max(0.0, 1.0 - abs(measured - expected) / scale)


def tempo_fit(measured_bpm: float | None, target_bpm: float) -> float:
    """Octave-aware tempo match (onset trackers often land an octave off)."""
    if not measured_bpm:
        return 0.0
    candidates = (measured_bpm, measured_bpm * 2, measured_bpm / 2)
    err = min(abs(c - target_bpm) for c in candidates)
    return max(0.0, 1.0 - err / (target_bpm * 0.5))


def score_fit(intent: Intent, analysis: dict) -> dict:
    """Score how well a rendered candidate matches its intent (0..1 overall)."""
    target = intent.spectral_target
    dims: dict[str, float] = {}

    dims["tempo"] = tempo_fit(analysis.get("estimated_bpm"), intent.bpm)

    lufs = analysis.get("lufs")
    dims["loudness"] = _closeness(lufs, TARGET_LUFS, 9.0) if lufs is not None else 0.0

    sub_expected = 0.1 + 0.45 * target.sub_energy
    dims["sub"] = _closeness(analysis.get("sub_energy_ratio", 0.0), sub_expected, 0.5)

    centroid = analysis.get("spectral_centroid_mean", 0.0)
    measured_brightness = min(1.0, centroid / 4000.0)
    dims["brightness"] = _closeness(measured_brightness, target.brightness, 0.6)

    harsh_expected = target.harshness * 0.05
    dims["harshness"] = _closeness(analysis.get("harshness_proxy", 0.0), harsh_expected, 0.06)

    overall = sum(dims[k] * WEIGHTS[k] for k in WEIGHTS)
    return {
        "overall": round(overall, 4),
        "dimensions": {k: round(v, 4) for k, v in dims.items()},
        "on_target": overall >= 0.6,
    }


def rank_candidates(scored: list[tuple[int, dict]]) -> list[tuple[int, dict]]:
    """Sort (variant_index, fit) pairs best-first by overall score."""
    return sorted(scored, key=lambda item: item[1]["overall"], reverse=True)
