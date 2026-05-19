from __future__ import annotations
from pathlib import Path
import json, numpy as np, soundfile as sf, librosa, pyloudnorm as pyln
from librosa.feature.rhythm import tempo as estimate_tempo

def analyze_wav(path: Path) -> dict:
    y,sr=sf.read(path, always_2d=False)
    if getattr(y, 'ndim', 1)>1: y=y.mean(axis=1)
    duration=len(y)/sr
    meter=pyln.Meter(sr)
    try: lufs=float(meter.integrated_loudness(y))
    except Exception: lufs=float('nan')
    peak=float(20*np.log10(max(np.max(np.abs(y)),1e-9)))
    onset=librosa.onset.onset_strength(y=y, sr=sr)
    tempo=float(estimate_tempo(onset_envelope=onset, sr=sr)[0])
    centroid=librosa.feature.spectral_centroid(y=y, sr=sr)[0]
    bandwidth=librosa.feature.spectral_bandwidth(y=y, sr=sr)[0]
    zcr=librosa.feature.zero_crossing_rate(y)[0]
    stft=np.abs(librosa.stft(y, n_fft=2048, hop_length=512))
    freqs=librosa.fft_frequencies(sr=sr, n_fft=2048)
    total=float(stft.sum()+1e-9)
    sub=float(stft[freqs<90].sum()/total)
    low_mid=float(stft[(freqs>=90)&(freqs<500)].sum()/total)
    harsh=float(stft[(freqs>=3000)&(freqs<8000)].sum()/total)
    return {'path': str(path), 'duration_sec': round(duration,3), 'sample_rate': int(sr), 'estimated_bpm': round(tempo,2), 'lufs': round(lufs,2) if np.isfinite(lufs) else None, 'peak_dbfs': round(peak,2), 'spectral_centroid_mean': round(float(np.mean(centroid)),2), 'spectral_bandwidth_mean': round(float(np.mean(bandwidth)),2), 'rms': round(float(np.sqrt(np.mean(y*y))),5), 'zero_crossing_rate': round(float(np.mean(zcr)),5), 'transient_density': round(float(np.mean(onset)/(np.max(onset)+1e-9)),3) if len(onset) else 0, 'sub_energy_ratio': round(sub,4), 'low_mid_ratio': round(low_mid,4), 'harshness_proxy': round(harsh,4)}

def write_analysis(wav: Path) -> Path:
    data=analyze_wav(wav)
    out=wav.with_suffix('.analysis.json')
    out.write_text(json.dumps(data, indent=2))
    return out
