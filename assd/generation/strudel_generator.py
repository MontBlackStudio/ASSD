from __future__ import annotations
import hashlib, random
from assd.intent.schema import Intent
from assd.corpus.loader import CorpusEntry

def seed_for(intent: Intent, idx: int) -> int:
    raw=intent.model_dump_json()+str(idx)
    return int(hashlib.sha256(raw.encode()).hexdigest()[:8],16)

def generate_candidate(intent: Intent, examples: list[CorpusEntry], idx: int) -> str:
    rng=random.Random(seed_for(intent,idx))
    bpm=intent.bpm
    break_sample = rng.choice(['amen','breaks125','jvbass','bd'])
    density = max(4, int(8 + intent.drums.break_density*8))
    acid_gain = round(0.25 + intent.acid.presence*0.45,2)
    bass_gain = round(0.35 + intent.bass.presence*0.45,2)
    swing = round(intent.drums.swing,2)
    slice_order = ' '.join(str(i) for i in rng.sample(range(density), min(density,8)))
    return f'''setcps({bpm}/60/4)
stack(
  s("{break_sample}*{density}").slice({density}, "<{slice_order}>").gain(0.82).room(0.12).sometimesBy({swing}, x => x.speed(0.5)),
  s("bd ~ bd ~").gain({round(intent.drums.kick_weight,2)}).lpf(900),
  note("<0 0 3 0 6 5 3 0>").s("sawtooth").slow(2).octave(2).lpf(180).gain({bass_gain}),
  note("<0 12 7 3>").s("sawtooth").slow(4).lpf("<600 900 450 1200>").resonance({round(intent.acid.resonance,2)}).gain({acid_gain})
).compressor("-18:4:10:0.1")'''

def validate_code(code: str) -> list[str]:
    errors=[]
    if not code.strip(): errors.append('empty code')
    if '```' in code: errors.append('markdown fence found')
    if len(code.splitlines()) < 2: errors.append('too short')
    if not any(tok in code for tok in ['stack(', 's(', 'note(']): errors.append('no Strudel-like primitives found')
    return errors
