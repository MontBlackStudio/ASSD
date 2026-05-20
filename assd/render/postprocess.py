from __future__ import annotations

from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf


def normalize_loudness(
    path: Path,
    target_lufs: float = -14.0,
    peak_ceiling: float = 0.891,  # ~ -1 dBFS
    max_gain_db: float = 24.0,
) -> dict:
    """Loudness-normalize a render in-place toward an integrated LUFS target.

    ASSD generates raw loop material, not mastered packs, but candidates need a
    consistent loudness so analysis/rating is comparable across renders. We aim
    for an integrated LUFS target and then guard against clipping with a true-peak
    ceiling, choosing whichever gain is more conservative.
    """
    data, sample_rate = sf.read(path, always_2d=True)
    if not data.size:
        return {"applied": False, "reason": "empty_audio", "gain_db": 0.0}

    peak = float(np.max(np.abs(data)))
    if peak <= 0:
        return {"applied": False, "reason": "silent_audio", "gain_db": 0.0}

    mono = data.mean(axis=1)
    meter = pyln.Meter(sample_rate)
    try:
        loudness = float(meter.integrated_loudness(mono))
    except Exception:
        loudness = float("nan")

    if np.isfinite(loudness) and loudness > -70.0:
        loudness_gain_db = target_lufs - loudness
    else:
        # Too quiet/short for a reliable LUFS reading: fall back to peak targeting.
        loudness_gain_db = 20.0 * np.log10(peak_ceiling / peak)

    loudness_gain_db = float(np.clip(loudness_gain_db, -max_gain_db, max_gain_db))
    gain = 10.0 ** (loudness_gain_db / 20.0)

    # Never let the loudness gain push the true peak over the ceiling.
    if peak * gain > peak_ceiling:
        gain = peak_ceiling / peak

    if abs(20.0 * np.log10(max(gain, 1e-9))) < 0.1:
        return {
            "applied": False,
            "reason": "already_on_target",
            "input_lufs": round(loudness, 2) if np.isfinite(loudness) else None,
            "target_lufs": target_lufs,
            "gain_db": 0.0,
        }

    processed = np.clip(data * gain, -peak_ceiling, peak_ceiling)
    sf.write(path, processed, sample_rate)
    return {
        "applied": True,
        "input_lufs": round(loudness, 2) if np.isfinite(loudness) else None,
        "target_lufs": target_lufs,
        "gain_db": round(20.0 * np.log10(gain), 3),
        "output_peak": float(np.max(np.abs(processed))),
    }
