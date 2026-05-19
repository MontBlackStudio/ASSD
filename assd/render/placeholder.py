from __future__ import annotations
from pathlib import Path
import hashlib
import numpy as np
import soundfile as sf
from assd.intent.schema import Intent

def render_placeholder(intent: Intent, candidate_code: str, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    sr=intent.render.sample_rate
    seconds = intent.duration_bars * 4 * 60 / intent.bpm
    n=int(sr*seconds)
    t=np.linspace(0, seconds, n, endpoint=False)
    seed=int(hashlib.sha256(candidate_code.encode()).hexdigest()[:8],16)
    rng=np.random.default_rng(seed)
    kick=np.zeros(n)
    beat=60/intent.bpm
    for i in range(int(seconds/beat)):
        pos=int(i*beat*sr)
        length=min(int(0.08*sr), n-pos)
        if length>0:
            env=np.exp(-np.linspace(0,7,length))
            kick[pos:pos+length]+=np.sin(2*np.pi*(55+30*env)*np.arange(length)/sr)*env*intent.drums.kick_weight
    sub=np.sin(2*np.pi*43*t)*(0.25+intent.bass.sub_focus*0.25)
    grit=rng.normal(0,0.05+intent.drums.break_density*0.08,n)
    acid=np.sin(2*np.pi*(110+70*np.sin(2*np.pi*t/2))*t)*(0.03+intent.acid.presence*0.10)
    audio=kick+sub+grit+acid
    audio=np.tanh(audio*0.8)
    sf.write(out, audio, sr, subtype='PCM_24')
    return out
