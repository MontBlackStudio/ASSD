from __future__ import annotations

import json
from pathlib import Path

import librosa
import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from librosa.feature.rhythm import tempo as estimate_tempo


def _band_ratio(stft: np.ndarray, freqs: np.ndarray, lo: float, hi: float) -> float:
    total = float(stft.sum() + 1e-9)
    mask = (freqs >= lo) & (freqs < hi)
    return float(stft[mask].sum() / total)


def analyze_wav(path: Path) -> dict:
    y, sr = sf.read(path, always_2d=False)
    if getattr(y, "ndim", 1) > 1:
        y = y.mean(axis=1)
    duration = len(y) / sr

    try:
        lufs = float(pyln.Meter(sr).integrated_loudness(y))
    except Exception:
        lufs = float("nan")
    peak = float(20 * np.log10(max(np.max(np.abs(y)), 1e-9)))

    onset = librosa.onset.onset_strength(y=y, sr=sr)
    tempo = float(estimate_tempo(onset_envelope=onset, sr=sr)[0])

    centroid = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
    bandwidth = librosa.feature.spectral_bandwidth(y=y, sr=sr)[0]
    zcr = librosa.feature.zero_crossing_rate(y)[0]

    stft = np.abs(librosa.stft(y, n_fft=2048, hop_length=512))
    freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)

    return {
        "path": str(path),
        "duration_sec": round(duration, 3),
        "sample_rate": int(sr),
        "estimated_bpm": round(tempo, 2),
        "lufs": round(lufs, 2) if np.isfinite(lufs) else None,
        "peak_dbfs": round(peak, 2),
        "spectral_centroid_mean": round(float(np.mean(centroid)), 2),
        "spectral_bandwidth_mean": round(float(np.mean(bandwidth)), 2),
        "rms": round(float(np.sqrt(np.mean(y * y))), 5),
        "zero_crossing_rate": round(float(np.mean(zcr)), 5),
        "transient_density": round(float(np.mean(onset) / (np.max(onset) + 1e-9)), 3) if len(onset) else 0,
        "sub_energy_ratio": round(_band_ratio(stft, freqs, 0, 90), 4),
        "low_mid_ratio": round(_band_ratio(stft, freqs, 90, 500), 4),
        "harshness_proxy": round(_band_ratio(stft, freqs, 3000, 8000), 4),
    }


def write_analysis(wav: Path) -> Path:
    data = analyze_wav(wav)
    out = wav.with_suffix(".analysis.json")
    out.write_text(json.dumps(data, indent=2))
    return out
