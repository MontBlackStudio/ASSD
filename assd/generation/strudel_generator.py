from __future__ import annotations

import hashlib
import random

from assd.corpus.loader import CorpusEntry
from assd.intent.schema import Intent

BREAK_SAMPLES = ("amen", "breaks125", "think", "jungle")
KNOWN_BREAKS = ("amen", "breaks125", "think", "jungle", "breaks157", "breakbeat")


def seed_for(intent: Intent, idx: int) -> int:
    raw = intent.model_dump_json() + str(idx)
    return int(hashlib.sha256(raw.encode()).hexdigest()[:8], 16)


def _corpus_signal(examples: list[CorpusEntry]) -> dict:
    """Distil few-shot examples into concrete generation hints.

    Now that the candidate's Strudel code is actually rendered, the retrieved
    corpus must steer real output: which break sample tends to work, and how
    dense the breaks usually are for this kind of intent.
    """
    break_votes: dict[str, int] = {}
    densities: list[float] = []
    for entry in examples:
        for sample in KNOWN_BREAKS:
            if sample in entry.strudel_code or sample in entry.tags:
                break_votes[sample] = break_votes.get(sample, 0) + 1
        value = entry.intent_features.get("drums.break_density")
        if isinstance(value, (int, float)):
            densities.append(float(value))
    preferred_break = max(break_votes, key=break_votes.get) if break_votes else None
    avg_density = sum(densities) / len(densities) if densities else None
    return {"preferred_break": preferred_break, "avg_density": avg_density}


def _pick_break_sample(intent: Intent, signal: dict, rng: random.Random) -> str:
    if signal["preferred_break"]:
        return signal["preferred_break"]
    sources = set(intent.drums.preferred_sources)
    if "dark_jungle" in intent.family or {"amen", "think"} & sources:
        return rng.choice(["amen", "breaks125", "think"])
    return rng.choice(["amen", "breaks125"])


def _break_density(intent: Intent, signal: dict) -> float:
    density = intent.drums.break_density
    if signal["avg_density"] is not None:
        density = 0.6 * density + 0.4 * signal["avg_density"]
    return max(0.0, min(1.0, density))


def _slice_sequence(slices: int, density: float, rng: random.Random) -> str:
    """Build a musical slice index sequence (mini-notation) for a chopped break.

    Forward-leaning order with stutters and occasional rests so the break grooves
    instead of machine-gunning a single hit. Rest probability falls as density
    rises, keeping dense jungle solid and sparser intents breathing.
    """
    order = list(range(slices))
    # A couple of deterministic stutters/swaps give the break its jungle motion.
    for _ in range(max(1, slices // 4)):
        i = rng.randrange(slices)
        j = rng.randrange(slices)
        order[i], order[j] = order[j], order[i]
    rest_prob = max(0.0, 0.22 - density * 0.22)
    tokens = []
    for index in order:
        if rng.random() < rest_prob:
            tokens.append("~")
        else:
            tokens.append(str(index))
    return " ".join(tokens)


def generate_candidate(intent: Intent, examples: list[CorpusEntry], idx: int) -> str:
    rng = random.Random(seed_for(intent, idx))
    signal = _corpus_signal(examples)
    bpm = intent.bpm
    cps = round(bpm / 60 / 4, 6)

    density = _break_density(intent, signal)
    break_sample = _pick_break_sample(intent, signal, rng)
    slices = int(8 + round(density * 8))  # 8..16 slices per bar
    slice_seq = _slice_sequence(slices, density, rng)
    swing = round(intent.drums.swing, 3)
    # Humanization nudges the break slightly off-grid; ghost retriggers add motion.
    ghost = round(0.08 + density * 0.18, 3)

    layers: list[str] = []

    break_line = (
        f'  s("{break_sample}").slice({slices}, "{slice_seq}")'
        f'.gain({round(0.74 + density * 0.12, 3)})'
        f'.swingBy({round(swing / 3, 4)}, 8)'
        f'.sometimesBy({ghost}, x => x.speed(2))'
        f'.room({round(0.08 + (1 - intent.spectral_target.brightness) * 0.12, 3)})'
    )
    layers.append(break_line)

    # Kick skeleton: euclidean for jungle weight, four-on-floor for techno-leaning.
    kick = intent.drums.kick_weight
    if "dark_jungle" in intent.family:
        pulses = 2 + int(round(kick * 3))  # 2..5 kicks in 16
        kick_line = f'  s("bd").euclid({pulses}, 16).gain({round(0.85 + kick * 0.3, 3)}).lpf(900)'
    else:
        kick_line = f'  s("bd*4").gain({round(0.85 + kick * 0.3, 3)}).lpf(900)'
    layers.append(kick_line)

    if density > 0.4:
        layers.append(f'  s("~ cp ~ cp").gain({round(0.3 + density * 0.18, 3)}).room(0.18)')

    # Sub bass on its own orbit, locked under the break.
    if intent.bass.presence > 0.15:
        bass_lpf = int(150 + intent.bass.sub_focus * 120)
        bass_line = (
            f'  note("<0 0 3 0 6 5 3 0>").s("sawtooth").slow(2).octave(2)'
            f'.lpf({bass_lpf}).gain({round(0.4 + intent.bass.presence * 0.35, 3)}).orbit(1)'
        )
        layers.append(bass_line)

    # Acid signal: resonant moving filter, buried as a background transmission.
    if intent.acid.presence > 0.25:
        acid_line = (
            f'  note("<0 12 7 3>").s("sawtooth").slow(4)'
            f'.lpf("<{_acid_cutoffs(intent, rng)}>")'
            f'.resonance({round(intent.acid.resonance, 3)})'
            f'.gain({round(0.25 + intent.acid.presence * 0.35, 3)}).orbit(2)'
        )
        layers.append(acid_line)

    forbidden = {item.lower() for item in intent.forbidden + intent.mood.avoid}
    if intent.pads.presence > 0.2 and not any("pad" in item for item in forbidden):
        layers.append(
            f'  note("<c2 g2>").s("sawtooth").slow(8).lpf(500)'
            f'.gain({round(intent.pads.presence * 0.3, 3)}).room(0.4).orbit(3)'
        )

    body = ",\n".join(layers)
    return f"setcps({cps})\nstack(\n{body}\n).compressor(\"-18:4:10:0.1\")"


def _acid_cutoffs(intent: Intent, rng: random.Random) -> str:
    base = 350 + intent.spectral_target.brightness * 500
    steps = [int(base * f) for f in (1.0, 1.6, 0.8, 2.2)]
    rng.shuffle(steps)
    return " ".join(str(s) for s in steps)


def validate_code(code: str) -> list[str]:
    errors = []
    if not code.strip():
        errors.append("empty code")
    if "```" in code:
        errors.append("markdown fence found")
    if len(code.splitlines()) < 2:
        errors.append("too short")
    if not any(tok in code for tok in ["stack(", "s(", "note("]):
        errors.append("no Strudel-like primitives found")
    return errors
