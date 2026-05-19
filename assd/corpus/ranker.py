from __future__ import annotations
from assd.intent.schema import Intent
from .loader import CorpusEntry

TIER_WEIGHT={"canonical":1.0,"starred":0.75,"accepted":0.35,"raw":0.05,"rejected":-0.5,"anti-pattern":-0.8}

def _overlap(a,b):
    sa,sb=set(a),set(b)
    return len(sa & sb)/max(1,len(sa|sb))

def score(entry: CorpusEntry, intent: Intent) -> float:
    s=0.0
    s += 3.0*_overlap(entry.family, intent.family)
    intent_tags = set(intent.family + intent.mood.primary + intent.mood.secondary + intent.drums.preferred_sources + intent.bass.texture)
    s += 2.0*_overlap(entry.tags, intent_tags)
    forbidden=set(intent.forbidden + intent.mood.avoid + intent.drums.avoid + intent.acid.avoid)
    s -= 3.0*len(set(entry.tags)&forbidden)
    s -= 2.0*len(set(entry.anti_tags)&intent_tags)
    lo,hi=entry.bpm_range
    if lo <= intent.bpm <= hi: s += 1.0
    else: s -= min(abs(intent.bpm-lo), abs(intent.bpm-hi))/30
    for key,target in {
        'drums.break_density': intent.drums.break_density,
        'bass.sub_focus': intent.bass.sub_focus,
        'acid.presence': intent.acid.presence,
        'spectral_target.brightness': intent.spectral_target.brightness,
    }.items():
        if key in entry.intent_features:
            s += 1.0 - abs(float(entry.intent_features[key])-target)
    s += TIER_WEIGHT.get(entry.tier,0)
    return s

def retrieve(entries: list[CorpusEntry], intent: Intent, k:int=5) -> list[tuple[float,CorpusEntry]]:
    ranked=sorted(((score(e,intent),e) for e in entries), key=lambda x:x[0], reverse=True)
    return ranked[:k]
