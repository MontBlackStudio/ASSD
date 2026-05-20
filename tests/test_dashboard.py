import json
import sqlite3
import wave
from pathlib import Path

from assd import db
from assd.dashboard import collect_dashboard_state


def _tiny_wav(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(44100)
        wav.writeframes(b"\x00\x00" * 128)


def test_collect_dashboard_state_summarizes_generations(tmp_path):
    db_path = tmp_path / "assd.sqlite"
    render_root = tmp_path / "renders"
    wav_path = render_root / "gen_test" / "candidate_01.wav"
    _tiny_wav(wav_path)
    intent = {"project":"ASSD","universe":"Sector 212","bpm":162,"family":["jungle","acid"]}
    analysis = {"duration_sec":1.5,"estimated_bpm":162.0,"lufs":-13.2,"peak_dbfs":-1.0,"transient_density":0.42}
    with sqlite3.connect(db_path) as con:
        con.executescript(db.SCHEMA)
        con.execute("INSERT INTO generations VALUES (?,?,?,?)", ("gen_test", "dark jungle acid", json.dumps(intent), "2026-05-20T00:00:00Z"))
        con.execute(
            "INSERT INTO candidates VALUES (?,?,?,?,?,?,?,?)",
            ("cand_test", "gen_test", 1, "s('bd sd')", str(wav_path), json.dumps(analysis), "analyzed", "2026-05-20T00:00:01Z"),
        )
        con.execute("INSERT INTO ratings VALUES (?,?,?,?,?)", ("rate_test", "cand_test", "star", "keeper", "2026-05-20T00:00:02Z"))
        con.execute(
            "INSERT INTO corpus_entries VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            ("corp_test", "starred", "cand_test", "[]", "[]", "[]", 154, 170, "{}", "s('bd')", "keeper", "2026-05-20T00:00:03Z"),
        )
    state = collect_dashboard_state(db_path=db_path, render_root=render_root)
    assert state["totals"] == {"generations":1,"candidates":1,"ratings":1,"corpus_entries":1}
    assert state["status_counts"] == [{"status":"analyzed","count":1}]
    assert state["rating_counts"] == [{"rating":"star","count":1}]
    candidate = state["generations"][0]["candidates"][0]
    assert candidate["audio_url"] == "/audio/gen_test/candidate_01.wav"
    assert candidate["analysis"]["estimated_bpm"] == 162.0
    assert candidate["latest_rating"] == "star"
