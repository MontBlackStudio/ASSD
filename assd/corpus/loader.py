from __future__ import annotations
import json
from pathlib import Path
from dataclasses import dataclass
from assd.config import settings

@dataclass
class CorpusEntry:
    id: str
    tier: str
    family: list[str]
    bpm_range: tuple[int,int]
    tags: list[str]
    anti_tags: list[str]
    intent_features: dict
    strudel_code: str
    notes: str

def load_files(root: Path | None = None) -> list[CorpusEntry]:
    root = root or settings.corpus_root
    entries=[]
    for path in sorted(root.glob('**/*.json')):
        data=json.loads(path.read_text())
        br=data.get('bpm_range',[60,220])
        entries.append(CorpusEntry(
            id=data['id'], tier=data.get('tier','accepted'), family=data.get('family',[]),
            bpm_range=(int(br[0]), int(br[1])), tags=data.get('tags',[]), anti_tags=data.get('anti_tags',[]),
            intent_features=data.get('intent_features',{}), strudel_code=data.get('strudel_code',''), notes=data.get('notes','')
        ))
    return entries
