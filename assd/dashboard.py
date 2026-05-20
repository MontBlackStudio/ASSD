from __future__ import annotations

import json
import sqlite3
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from assd.config import settings
from assd import db


def _safe_json_loads(value: str | None, fallback):
    if not value:
        return fallback
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return fallback


def _relative_to_root(path: str | None, root: Path) -> str | None:
    if not path:
        return None
    try:
        return str(Path(path).resolve().relative_to(root.resolve()))
    except ValueError:
        return None


def collect_dashboard_state(db_path: Path | None = None, render_root: Path | None = None) -> dict:
    db_path = db_path or settings.db_path
    render_root = render_root or settings.render_root
    with db.connect(db_path) as init_con:
        init_con.executescript(db.SCHEMA)
    with sqlite3.connect(db_path) as con:
        con.row_factory = sqlite3.Row
        totals = {
            "generations": con.execute("SELECT COUNT(*) FROM generations").fetchone()[0],
            "candidates": con.execute("SELECT COUNT(*) FROM candidates").fetchone()[0],
            "ratings": con.execute("SELECT COUNT(*) FROM ratings").fetchone()[0],
            "corpus_entries": con.execute("SELECT COUNT(*) FROM corpus_entries").fetchone()[0],
        }
        status_counts = [
            dict(row)
            for row in con.execute(
                "SELECT status, COUNT(*) AS count FROM candidates GROUP BY status ORDER BY count DESC, status"
            ).fetchall()
        ]
        rating_counts = [
            dict(row)
            for row in con.execute(
                "SELECT rating, COUNT(*) AS count FROM ratings GROUP BY rating ORDER BY count DESC, rating"
            ).fetchall()
        ]
        corpus_tiers = [
            dict(row)
            for row in con.execute(
                "SELECT tier, COUNT(*) AS count FROM corpus_entries GROUP BY tier ORDER BY count DESC, tier"
            ).fetchall()
        ]
        generations = []
        generation_rows = con.execute(
            "SELECT id, prompt, intent_json, created_at FROM generations ORDER BY created_at DESC LIMIT 25"
        ).fetchall()
        for grow in generation_rows:
            intent = _safe_json_loads(grow["intent_json"], {})
            candidates = []
            for crow in con.execute(
                """
                SELECT c.id, c.variant_index, c.strudel_code, c.wav_path, c.analysis_json, c.status, c.created_at,
                       r.rating AS latest_rating, r.reason AS latest_reason
                FROM candidates c
                LEFT JOIN ratings r ON r.id = (
                    SELECT id FROM ratings WHERE candidate_id = c.id ORDER BY created_at DESC LIMIT 1
                )
                WHERE c.generation_id = ?
                ORDER BY c.variant_index
                """,
                (grow["id"],),
            ).fetchall():
                analysis = _safe_json_loads(crow["analysis_json"], {})
                wav_rel = _relative_to_root(crow["wav_path"], render_root)
                candidates.append(
                    {
                        "id": crow["id"],
                        "variant_index": crow["variant_index"],
                        "status": crow["status"],
                        "created_at": crow["created_at"],
                        "latest_rating": crow["latest_rating"],
                        "latest_reason": crow["latest_reason"],
                        "wav_path": crow["wav_path"],
                        "audio_url": f"/audio/{wav_rel}" if wav_rel else None,
                        "analysis": {
                            "duration_sec": analysis.get("duration_sec"),
                            "estimated_bpm": analysis.get("estimated_bpm"),
                            "lufs": analysis.get("lufs"),
                            "peak_dbfs": analysis.get("peak_dbfs"),
                            "sub_energy_ratio": analysis.get("sub_energy_ratio"),
                            "harshness_proxy": analysis.get("harshness_proxy"),
                            "transient_density": analysis.get("transient_density"),
                        },
                        "strudel_code": crow["strudel_code"],
                    }
                )
            generations.append(
                {
                    "id": grow["id"],
                    "prompt": grow["prompt"],
                    "created_at": grow["created_at"],
                    "intent": {
                        "project": intent.get("project"),
                        "universe": intent.get("universe"),
                        "bpm": intent.get("bpm"),
                        "family": intent.get("family", []),
                    },
                    "candidates": candidates,
                }
            )
    return {
        "repo_root": str(settings.repo_root),
        "db_path": str(db_path),
        "render_root": str(render_root),
        "totals": totals,
        "status_counts": status_counts,
        "rating_counts": rating_counts,
        "corpus_tiers": corpus_tiers,
        "generations": generations,
    }


INDEX_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>ASSD Machine</title>
  <style>
    :root { color-scheme: dark; --bg:#08090d; --panel:#11131b; --panel2:#181b26; --text:#f2f2f0; --muted:#9ca3af; --acid:#bcff2f; --cyan:#36f5ff; --pink:#ff2ea6; --line:#2a2f3d; }
    * { box-sizing: border-box; }
    body { margin:0; font-family: Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif; background: radial-gradient(circle at top left, #172033 0, #08090d 42rem); color:var(--text); }
    main { max-width: 1180px; margin: 0 auto; padding: 28px; }
    header { display:flex; justify-content:space-between; gap:20px; align-items:flex-start; margin-bottom:22px; }
    h1 { margin:0; font-size:42px; letter-spacing:-1.6px; }
    .tag { color:var(--acid); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
    .muted { color:var(--muted); }
    .grid { display:grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap:14px; margin:18px 0; }
    .card, .generation { background:linear-gradient(180deg, rgba(255,255,255,.045), rgba(255,255,255,.018)); border:1px solid var(--line); border-radius:18px; box-shadow:0 18px 60px rgba(0,0,0,.35); }
    .card { padding:18px; }
    .metric { font-size:32px; font-weight:800; }
    .label { color:var(--muted); font-size:13px; text-transform:uppercase; letter-spacing:.1em; }
    .generation { padding:18px; margin:16px 0; }
    .gen-head { display:flex; justify-content:space-between; gap:18px; align-items:flex-start; }
    .prompt { font-size:18px; line-height:1.35; font-weight:700; }
    .chips { display:flex; gap:8px; flex-wrap:wrap; margin-top:10px; }
    .chip { border:1px solid var(--line); background:var(--panel2); color:var(--muted); border-radius:999px; padding:5px 9px; font-size:12px; }
    .candidate { margin-top:14px; border-top:1px solid var(--line); padding-top:14px; display:grid; grid-template-columns: 190px 1fr; gap:16px; }
    .status { color:var(--cyan); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
    audio { width:100%; margin:8px 0; }
    pre { margin:0; max-height:180px; overflow:auto; white-space:pre-wrap; background:#07080c; border:1px solid var(--line); border-radius:12px; padding:12px; color:#d9f99d; font-size:12px; }
    .mini { display:grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap:8px; margin:8px 0; }
    .mini div { background:rgba(255,255,255,.035); border:1px solid var(--line); border-radius:10px; padding:8px; }
    button { background:var(--acid); color:#111; border:0; border-radius:999px; padding:10px 14px; font-weight:800; cursor:pointer; }
    @media (max-width:800px){ .grid,.mini{grid-template-columns:repeat(2,1fr)} .candidate{grid-template-columns:1fr} header{display:block} }
  </style>
</head>
<body>
<main>
  <header>
    <div>
      <div class="tag">ASSD / Algorithmic Sample & Stem Device</div>
      <h1>Machine Dashboard</h1>
      <div class="muted" id="paths">Loading local state...</div>
    </div>
    <button onclick="loadState()">Refresh</button>
  </header>
  <section class="grid" id="metrics"></section>
  <section id="generations"></section>
</main>
<script>
const fmt = v => (v === null || v === undefined || v === '') ? '—' : v;
function metric(label, value){ return `<div class="card"><div class="metric">${fmt(value)}</div><div class="label">${label}</div></div>`; }
function chip(text){ return `<span class="chip">${text}</span>`; }
function mini(label, value){ return `<div><div class="label">${label}</div><strong>${fmt(value)}</strong></div>`; }
async function loadState(){
  const res = await fetch('/api/state', {cache:'no-store'});
  const state = await res.json();
  document.getElementById('paths').textContent = `${state.db_path} · ${state.render_root}`;
  document.getElementById('metrics').innerHTML = [
    metric('Generations', state.totals.generations), metric('Candidates', state.totals.candidates),
    metric('Ratings', state.totals.ratings), metric('Corpus', state.totals.corpus_entries)
  ].join('');
  document.getElementById('generations').innerHTML = state.generations.map(g => `
    <article class="generation">
      <div class="gen-head">
        <div><div class="prompt">${g.prompt}</div><div class="chips">${chip(g.id)}${chip(g.created_at)}${chip((g.intent.family||[]).join(', ') || 'no family')}${chip((g.intent.bpm||'—') + ' bpm')}</div></div>
        <div class="muted">${g.candidates.length} candidates</div>
      </div>
      ${g.candidates.map(c => `
        <div class="candidate">
          <div>
            <div class="tag">candidate ${String(c.variant_index).padStart(2,'0')}</div>
            <div class="status">${c.status}</div>
            <div class="muted">${c.latest_rating ? 'rated: ' + c.latest_rating : 'unrated'}</div>
            ${c.audio_url ? `<audio controls src="${c.audio_url}"></audio>` : '<div class="muted">no wav yet</div>'}
          </div>
          <div>
            <div class="mini">
              ${mini('BPM', c.analysis.estimated_bpm)}${mini('LUFS', c.analysis.lufs)}${mini('Peak', c.analysis.peak_dbfs)}${mini('Density', c.analysis.transient_density)}
            </div>
            <pre>${c.strudel_code.replace(/[&<>]/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[ch]))}</pre>
          </div>
        </div>`).join('')}
    </article>`).join('');
}
loadState();
</script>
</body>
</html>
"""


class DashboardHandler(BaseHTTPRequestHandler):
    def _send(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:
        return

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self._send(200, "text/html; charset=utf-8", INDEX_HTML.encode("utf-8"))
            return
        if parsed.path == "/api/state":
            body = json.dumps(collect_dashboard_state(), indent=2).encode("utf-8")
            self._send(200, "application/json; charset=utf-8", body)
            return
        if parsed.path.startswith("/audio/"):
            rel = parsed.path.removeprefix("/audio/")
            audio_path = (settings.render_root / rel).resolve()
            try:
                audio_path.relative_to(settings.render_root.resolve())
            except ValueError:
                self._send(403, "text/plain; charset=utf-8", b"forbidden")
                return
            if not audio_path.exists() or audio_path.suffix.lower() != ".wav":
                self._send(404, "text/plain; charset=utf-8", b"not found")
                return
            self._send(200, "audio/wav", audio_path.read_bytes())
            return
        self._send(404, "text/plain; charset=utf-8", b"not found")


def serve_dashboard(host: str = "127.0.0.1", port: int = 8765, open_browser: bool = True) -> None:
    server = ThreadingHTTPServer((host, port), DashboardHandler)
    url = f"http://{host}:{port}"
    if open_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    print(f"ASSD dashboard running at {url}")
    print("Press Ctrl+C to stop.")
    server.serve_forever()
