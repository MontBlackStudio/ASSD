from __future__ import annotations
import sqlite3, json, uuid
from pathlib import Path
from datetime import datetime, timezone
from .config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS generations (
  id TEXT PRIMARY KEY,
  prompt TEXT NOT NULL,
  intent_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS candidates (
  id TEXT PRIMARY KEY,
  generation_id TEXT NOT NULL,
  variant_index INTEGER NOT NULL,
  strudel_code TEXT NOT NULL,
  wav_path TEXT,
  analysis_json TEXT,
  status TEXT NOT NULL DEFAULT 'generated',
  created_at TEXT NOT NULL,
  FOREIGN KEY(generation_id) REFERENCES generations(id)
);
CREATE TABLE IF NOT EXISTS ratings (
  id TEXT PRIMARY KEY,
  candidate_id TEXT NOT NULL,
  rating TEXT NOT NULL,
  reason TEXT,
  created_at TEXT NOT NULL,
  FOREIGN KEY(candidate_id) REFERENCES candidates(id)
);
CREATE TABLE IF NOT EXISTS corpus_entries (
  id TEXT PRIMARY KEY,
  tier TEXT NOT NULL,
  source_candidate_id TEXT,
  family_json TEXT NOT NULL,
  tags_json TEXT NOT NULL,
  anti_tags_json TEXT NOT NULL,
  bpm_min INTEGER,
  bpm_max INTEGER,
  intent_json TEXT NOT NULL,
  strudel_code TEXT NOT NULL,
  notes TEXT,
  created_at TEXT NOT NULL
);
"""

def now(): return datetime.now(timezone.utc).isoformat()
def connect(path: Path | None = None):
    p = path or settings.db_path
    p.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(p)
def init_db():
    with connect() as con: con.executescript(SCHEMA)
def new_id(prefix: str) -> str: return f"{prefix}_{uuid.uuid4().hex[:12]}"
def insert_generation(prompt: str, intent: dict) -> str:
    init_db(); gid=new_id('gen')
    with connect() as con:
        con.execute('INSERT INTO generations VALUES (?,?,?,?)',(gid,prompt,json.dumps(intent,indent=2),now()))
    return gid
def insert_candidate(generation_id: str, idx: int, code: str) -> str:
    cid=new_id('cand')
    with connect() as con:
        con.execute('INSERT INTO candidates(id,generation_id,variant_index,strudel_code,created_at) VALUES (?,?,?,?,?)',(cid,generation_id,idx,code,now()))
    return cid
