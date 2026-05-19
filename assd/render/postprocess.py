from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf


def normalize_peak(path: Path, target_peak: float = 0.35, ceiling: float = 0.95) -> dict:
    """Apply simple peak normalization in-place.

    This is intentionally conservative: ASSD is generating raw loop material, not a
    mastered sample pack. We only prevent unusably quiet candidate renders.
    """
    data, sample_rate = sf.read(path, always_2d=True)
    peak = float(np.max(np.abs(data))) if data.size else 0.0
    if peak <= 0:
        return {
            "applied": False,
            "reason": "silent_audio",
            "input_peak": peak,
            "target_peak": target_peak,
            "gain_multiplier": 1.0,
        }
    target_peak = min(target_peak, ceiling)
    gain = target_peak / peak
    if abs(gain - 1.0) <= 0.05:
        return {
            "applied": False,
            "reason": "already_near_target",
            "input_peak": peak,
            "target_peak": target_peak,
            "gain_multiplier": 1.0,
        }
    processed = np.clip(data * gain, -ceiling, ceiling)
    sf.write(path, processed, sample_rate)
    return {
        "applied": True,
        "input_peak": peak,
        "target_peak": target_peak,
        "gain_multiplier": float(gain),
        "output_peak": float(np.max(np.abs(processed))),
    }
