from __future__ import annotations
import re
from .schema import Intent, Mood, Drums, Bass, Acid, Pads, SpectralTarget, RenderSpec

FORBIDDEN_DEFAULTS = ["festival riser", "clean EDM drop", "uplifting melody", "four chord progression"]

def _has(text: str, *words: str) -> bool:
    t = text.lower()
    return any(w in t for w in words)

def expand_mock(prompt: str, variants: int = 3) -> Intent:
    t = prompt.lower()
    bpm_match = re.search(r"(1[2-9]\d|2[01]\d|220|[6-9]\d)\s*bpm", t)
    bpm = int(bpm_match.group(1)) if bpm_match else (162 if _has(t, "jungle", "break") else 135)
    family = []
    if _has(t, "jungle", "amen", "break"):
        family.append("dark_jungle")
    if _has(t, "acid", "303"):
        family.append("acid_techno")
    if _has(t, "techno", "warehouse"):
        family.append("dark_techno")
    if not family:
        family = ["algorave", "dark_techno"]
    no_pads = _has(t, "no pads", "sin pads")
    clean_forbidden = [x.strip() for x in re.findall(r"no ([a-z0-9 _-]+)", t)]
    forbidden = sorted(set(FORBIDDEN_DEFAULTS + clean_forbidden))
    return Intent(
        title_hint="sector 212 transmission" if _has(t, "sector") else "acid 024 loop",
        bpm=bpm,
        duration_bars=8,
        family=family,
        mood=Mood(primary=["nocturnal", "industrial"], secondary=["submerged", "machine_funk"], avoid=["festival", "edm_clean", "happy_rave"]),
        drums=Drums(break_density=0.88 if _has(t,"jungle","amen","break") else 0.45, kick_weight=0.65, swing=0.18, humanization=0.22, preferred_sources=["amen","think"] if _has(t,"jungle","amen") else ["machine"], avoid=["trap hats","big room claps"]),
        bass=Bass(presence=0.78, sub_focus=0.82, movement="syncopated" if _has(t,"jungle","break") else "rolling", texture=["submerged","distorted","short_decay"]),
        acid=Acid(presence=0.62 if _has(t,"acid","303") else 0.25, resonance=0.65, role="background_signal", avoid=["cartoon_303","psytrance_squelch"]),
        pads=Pads(presence=0.05 if no_pads else 0.15, texture="radio_fog", brightness=0.2),
        spectral_target=SpectralTarget(brightness=0.42, low_mid=0.72, harshness=0.25, sub_energy=0.76),
        forbidden=forbidden,
        render=RenderSpec(variant_count=variants, seed_strategy="controlled_perturbation", sample_rate=48000, bit_depth=24),
    )
