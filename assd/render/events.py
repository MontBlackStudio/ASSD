from __future__ import annotations

import hashlib
import json
import random
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

from assd.intent.schema import Intent


@dataclass(frozen=True)
class DirtEvent:
    time_seconds: float
    sample: str
    orbit: int = 0
    gain: float = 1.0
    speed: float = 1.0
    pan: float | None = None
    cutoff: float | None = None
    resonance: float | None = None


def _event_seed(intent: Intent, candidate_code: str, variant_index: int) -> int:
    raw = intent.model_dump_json() + candidate_code + str(variant_index)
    return int(hashlib.sha256(raw.encode("utf-8")).hexdigest()[:8], 16)


def _duration_seconds(intent: Intent) -> float:
    # Strudel setcps in the generated code uses bpm / 60 / 4.
    # One cycle is four beats. duration_bars maps cleanly to 4/4 bars.
    return (60.0 / intent.bpm) * 4.0 * intent.duration_bars


def _pick_break_sample(intent: Intent, rng: random.Random, variant_index: int) -> str:
    families = set(intent.family)
    sources = set(intent.drums.preferred_sources)
    if "dark_jungle" in families or {"amen", "think"} & sources:
        choices = ["amen", "breaks125", "jvbass"]
        return choices[(variant_index - 1 + rng.randrange(len(choices))) % len(choices)]
    choices = ["bd", "cp", "hh"]
    return choices[(variant_index - 1 + rng.randrange(len(choices))) % len(choices)]


def recipe_weights(intent: Intent) -> dict[str, float]:
    families = set(intent.family)
    forbidden = {item.lower() for item in intent.forbidden + intent.mood.avoid}
    no_pads = any("pad" in item for item in forbidden)
    return {
        "amen_pressure": round(min(1.0, intent.drums.break_density * (1.05 if "dark_jungle" in families else 0.55)), 3),
        "submerged_bass": round(min(1.0, intent.bass.presence * 0.55 + intent.bass.sub_focus * 0.45), 3),
        "acid_signal": round(min(1.0, intent.acid.presence * 0.75 + intent.acid.resonance * 0.25), 3),
        "radio_fog": round(0.0 if no_pads else min(1.0, intent.pads.presence * 1.25 + (1.0 - intent.spectral_target.brightness) * 0.15), 3),
        "industrial_skeleton": round(min(1.0, 0.35 + intent.drums.kick_weight * 0.35 + intent.spectral_target.low_mid * 0.25), 3),
    }


def build_superdirt_events(intent: Intent, candidate_code: str, variant_index: int = 1) -> list[DirtEvent]:
    """Compile the current ASSD intent/candidate subset into timed SuperDirt events.

    This is intentionally a constrained adapter, not a full Strudel evaluator. It gives
    ASSD real candidate WAVs while keeping the next unknown narrow and inspectable.
    """
    rng = random.Random(_event_seed(intent, candidate_code, variant_index))
    duration = _duration_seconds(intent)
    beat = 60.0 / intent.bpm
    events: list[DirtEvent] = []

    break_sample = _pick_break_sample(intent, rng, variant_index)
    variant_density_push = ((variant_index - 2) * 0.08)
    break_step = max(beat / 3.0, beat * (1.22 - intent.drums.break_density - variant_density_push))
    t = beat * (0.125 * ((variant_index - 1) % 3))
    break_gain = round(0.78 + intent.drums.break_density * 0.42 + variant_index * 0.035, 3)
    while t < duration:
        if rng.random() < 0.78 + intent.drums.break_density * 0.18:
            events.append(
                DirtEvent(
                    time_seconds=round(t, 4),
                    sample=break_sample,
                    orbit=0,
                    gain=break_gain,
                    speed=rng.choice([0.5, 0.75, 1.0, 1.0, 1.25]),
                    pan=round(rng.uniform(0.25, 0.75), 3),
                )
            )
        t += break_step

    # Ground the loop with a dirty kick/snare skeleton so the render has mass even
    # before full Strudel semantics exist.
    bar = beat * 4.0
    bars = max(1, int(intent.duration_bars))
    for bar_index in range(bars):
        base = bar_index * bar
        events.append(DirtEvent(round(base, 4), "bd", 0, round(1.05 + intent.drums.kick_weight * 0.35, 3), 1.0, cutoff=1200.0))
        events.append(DirtEvent(round(base + beat * 2.0, 4), "bd", 0, round(0.95 + intent.drums.kick_weight * 0.28, 3), 1.0, cutoff=1050.0))
        if intent.drums.break_density > 0.55:
            events.append(DirtEvent(round(base + beat, 4), "sn", 0, 0.45, 1.0))
            events.append(DirtEvent(round(base + beat * 3.0, 4), "cp", 0, 0.38, 1.0))

    if intent.bass.presence > 0.15:
        bass_gain = round(0.3 + intent.bass.presence * 0.32, 3)
        for bar_index in range(0, bars, 2):
            base = bar_index * bar
            events.append(DirtEvent(round(base + beat * 0.5 + beat * 0.125 * (variant_index % 2), 4), "jvbass", 1, bass_gain, 0.5, cutoff=220.0 + variant_index * 30.0))
            events.append(DirtEvent(round(base + beat * (2.5 + 0.125 * variant_index), 4), "jvbass", 1, round(bass_gain * 0.9, 3), 0.75, cutoff=260.0 + variant_index * 30.0))

    if intent.acid.presence > 0.2:
        acid_gain = round(0.3 + intent.acid.presence * 0.34, 3)
        acid_sample = "sawtooth"
        for bar_index in range(0, bars, 2):
            base = bar_index * bar
            events.append(
                DirtEvent(
                    round(base + beat * rng.choice([0.25, 1.5, 2.25]), 4),
                    acid_sample,
                    2,
                    acid_gain,
                    rng.choice([0.5, 1.0, 1.5]),
                    cutoff=round(350 + intent.spectral_target.brightness * 700, 2),
                    resonance=round(intent.acid.resonance, 3),
                )
            )

    if intent.pads.presence > 0.2 and "no pads" not in {x.lower() for x in intent.forbidden}:
        events.append(DirtEvent(0.0, "pad", 3, round(intent.pads.presence * 0.35, 3), 0.25, cutoff=500.0))

    return sorted((event for event in events if 0 <= event.time_seconds < duration), key=lambda event: event.time_seconds)


def event_manifest(intent: Intent, events: list[DirtEvent], variant_index: int) -> dict:
    duration = _duration_seconds(intent)
    sample_counts = dict(sorted(Counter(event.sample for event in events).items()))
    return {
        "variant_index": variant_index,
        "bpm": intent.bpm,
        "duration_seconds": duration,
        "event_count": len(events),
        "sample_counts": sample_counts,
        "recipes": recipe_weights(intent),
        "events": [asdict(event) for event in sorted(events, key=lambda item: item.time_seconds)],
    }


def write_event_manifest(path: Path, intent: Intent, events: list[DirtEvent], variant_index: int) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(event_manifest(intent, events, variant_index), indent=2))
    return path


def event_to_osc_args(event: DirtEvent, port_cps: float) -> list[str | int | float]:
    # cycle/delta are set from absolute timing so SuperDirt receives normal tidal-ish metadata,
    # but actual scheduling is controlled by Python sleeps in the renderer.
    args: list[str | int | float] = [
        "orbit", event.orbit,
        "s", event.sample,
        "gain", float(event.gain),
        "speed", float(event.speed),
        "cps", float(port_cps),
        "cycle", float(event.time_seconds * port_cps),
        "delta", 0.25,
    ]
    if event.pan is not None:
        args.extend(["pan", float(event.pan)])
    if event.cutoff is not None:
        args.extend(["cutoff", float(event.cutoff)])
    if event.resonance is not None:
        args.extend(["resonance", float(event.resonance)])
    return args
