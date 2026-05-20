from __future__ import annotations
import json
from pathlib import Path
from typing import Literal
import typer
from assd.config import settings
from assd.intent.expand import expand_mock
from assd.intent.schema import Intent
from assd import db
from assd.corpus.loader import load_files
from assd.corpus.ranker import retrieve
from assd.generation.strudel_generator import generate_candidate, validate_code
from assd.render.base import RenderPrerequisiteError
from assd.render.placeholder_engine import PlaceholderRenderEngine
from assd.render.superdirt import SuperDirtRenderEngine
from assd.render.strudel_bridge import StrudelBridgeRenderEngine
from assd.render.smoke import SuperDirtSmokeError, run_superdirt_smoke
from assd.analysis.metrics import write_analysis
from assd.analysis.fit import score_fit, rank_candidates
from assd.dashboard import serve_dashboard

app = typer.Typer(help="ASSD local loop/sample machine")
db_app = typer.Typer(help="Database commands")
corpus_app = typer.Typer(help="Corpus commands")
app.add_typer(db_app, name="db")
app.add_typer(corpus_app, name="corpus")

@db_app.command("init")
def db_init():
    db.init_db()
    typer.echo(f"initialized {settings.db_path}")

@db_app.command("list-generations")
def list_generations():
    db.init_db()
    with db.connect() as con:
        rows=con.execute("SELECT id,prompt,created_at FROM generations ORDER BY created_at DESC LIMIT 20").fetchall()
    for gid,prompt,created_at in rows:
        typer.echo(f"{gid} | {created_at} | {prompt[:80]}")

@app.command()
def expand(prompt: str, out: Path | None = None, variants: int = 3):
    intent=expand_mock(prompt, variants=variants)
    text=intent.model_dump_json(indent=2)
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text)
        typer.echo(str(out))
    else:
        typer.echo(text)

@app.command("validate-intent")
def validate_intent(path: Path):
    intent=Intent.model_validate_json(path.read_text())
    typer.echo(f"valid intent: {intent.project}/{intent.universe} {intent.bpm}bpm {intent.family}")

@corpus_app.command("list")
def corpus_list():
    entries=load_files()
    for e in entries:
        typer.echo(f"{e.id} [{e.tier}] {','.join(e.family)} {e.bpm_range} :: {e.notes}")

@corpus_app.command("retrieve")
def corpus_retrieve(intent_path: Path, k: int = 5):
    intent=Intent.model_validate_json(intent_path.read_text())
    entries=load_files()
    for s,e in retrieve(entries,intent,k=k):
        typer.echo(f"{s:.3f} | {e.id} [{e.tier}] {e.tags} :: {e.notes}")

def _generation_dir(gid: str) -> Path:
    return settings.render_root / gid

def _get_render_engine(engine: str):
    if engine == "placeholder":
        return PlaceholderRenderEngine()
    if engine == "superdirt":
        return SuperDirtRenderEngine()
    if engine == "strudel":
        return StrudelBridgeRenderEngine()
    raise typer.BadParameter("engine must be placeholder, superdirt, or strudel")

@app.command("dashboard")
def dashboard(
    host: str = "127.0.0.1",
    port: int = 8765,
    open_browser: bool = True,
):
    """Run the tiny local web dashboard for generations, candidates, WAVs, and ratings."""
    serve_dashboard(host=host, port=port, open_browser=open_browser)

@app.command("render-doctor")
def render_doctor():
    """Report local render prerequisites without mutating anything."""
    report = SuperDirtRenderEngine().version_report()
    typer.echo(json.dumps(report, indent=2))

@app.command("superdirt-smoke")
def superdirt_smoke(
    out: Path,
    seconds: float = 6.0,
    analyze: bool = True,
):
    """Create a real WAV by booting SuperDirt, sending OSC events, and recording SC output."""
    try:
        result = run_superdirt_smoke(out, seconds=seconds)
    except SuperDirtSmokeError as exc:
        raise typer.BadParameter(str(exc)) from exc
    payload = {
        "wav_path": str(result.wav_path),
        "duration_seconds": result.duration_seconds,
        "jack_started": result.jack_started,
        "bytes": result.wav_path.stat().st_size,
    }
    if analyze:
        apath = write_analysis(result.wav_path)
        payload["analysis_path"] = str(apath)
        payload["analysis"] = json.loads(apath.read_text())
    typer.echo(json.dumps(payload, indent=2))

@app.command("inspect-events")
def inspect_events(generation_id: str, candidate: int | None = None):
    """Print summaries for SuperDirt event manifests."""
    gdir = _generation_dir(generation_id)
    if candidate:
        manifests = [gdir / f"candidate_{candidate:02d}.events.json"]
    else:
        manifests = sorted(gdir.glob("candidate_*.events.json"))
    if not manifests or not any(path.exists() for path in manifests):
        raise typer.BadParameter(f"no event manifests found for {generation_id}")
    for path in manifests:
        if not path.exists():
            raise typer.BadParameter(f"event manifest not found: {path}")
        data = json.loads(path.read_text())
        idx = data.get("variant_index", "?")
        samples = data.get("sample_counts", {})
        recipes = data.get("recipes", {})
        sample_summary = ", ".join(f"{k}:{v}" for k, v in sorted(samples.items(), key=lambda item: (-item[1], item[0]))[:6])
        recipe_summary = ", ".join(f"{k}:{v}" for k, v in sorted(recipes.items(), key=lambda item: -item[1]))
        typer.echo(f"candidate {idx} | events={data.get('event_count')} | duration={round(data.get('duration_seconds', 0), 2)}s")
        typer.echo(f"  samples={sample_summary}")
        typer.echo(f"  recipes={recipe_summary}")


@app.command()
def generate(
    prompt: str,
    variants: int = 3,
    render: bool = False,
    analyze: bool = False,
    engine: Literal["placeholder", "superdirt", "strudel"] = "placeholder",
):
    db.init_db()
    intent=expand_mock(prompt, variants=variants)
    gid=db.insert_generation(prompt, intent.model_dump())
    gdir=_generation_dir(gid); gdir.mkdir(parents=True, exist_ok=True)
    (gdir/'intent.json').write_text(intent.model_dump_json(indent=2))
    ranked = retrieve(load_files(), intent, k=8)
    examples=[e for score,e in ranked if e.tier not in {'rejected','anti-pattern'}][:5]
    manifest={'generation_id':gid,'prompt':prompt,'examples':[e.id for e in examples],'candidates':[]}
    for idx in range(1,variants+1):
        code=generate_candidate(intent, examples, idx)
        errors=validate_code(code)
        if errors: raise typer.BadParameter(f"candidate {idx} invalid: {errors}")
        cid=db.insert_candidate(gid, idx, code)
        cpath=gdir/f'candidate_{idx:02d}.strudel'
        cpath.write_text(code)
        item={'candidate_id':cid,'variant_index':idx,'strudel_path':str(cpath)}
        if render:
            wav=gdir/f'candidate_{idx:02d}.wav'
            renderer = _get_render_engine(engine)
            try:
                result = renderer.render(intent, code, wav)
            except RenderPrerequisiteError as exc:
                raise typer.BadParameter(str(exc)) from exc
            _update_candidate(cid, wav_path=str(result.wav_path), status=f'rendered:{result.engine}')
            item['wav_path']=str(result.wav_path)
            item['render_engine']=result.engine
            item['render_details']=result.details
            if analyze:
                apath=write_analysis(result.wav_path)
                analysis=json.loads(apath.read_text())
                analysis['fit']=score_fit(intent, analysis)
                apath.write_text(json.dumps(analysis, indent=2))
                _update_candidate(cid, analysis_json=json.dumps(analysis), status='analyzed')
                item['analysis_path']=str(apath)
                item['fit']=analysis['fit']
        manifest['candidates'].append(item)
    scored=[(c['variant_index'], c['fit']) for c in manifest['candidates'] if 'fit' in c]
    if scored:
        ranking=rank_candidates(scored)
        manifest['ranking']=[idx for idx,_ in ranking]
        manifest['selected']=ranking[0][0]
    (gdir/'manifest.json').write_text(json.dumps(manifest,indent=2))
    typer.echo(json.dumps(manifest,indent=2))

@app.command()
def render(
    generation_id: str,
    candidate: int | None = None,
    engine: Literal["placeholder", "superdirt", "strudel"] = "placeholder",
):
    db.init_db(); gdir=_generation_dir(generation_id)
    intent=Intent.model_validate_json((gdir/'intent.json').read_text())
    with db.connect() as con:
        if candidate:
            rows=con.execute("SELECT id,variant_index,strudel_code FROM candidates WHERE generation_id=? AND variant_index=?",(generation_id,candidate)).fetchall()
        else:
            rows=con.execute("SELECT id,variant_index,strudel_code FROM candidates WHERE generation_id=? ORDER BY variant_index",(generation_id,)).fetchall()
    renderer = _get_render_engine(engine)
    for cid,idx,code in rows:
        wav=gdir/f'candidate_{idx:02d}.wav'
        try:
            result = renderer.render(intent, code, wav)
        except RenderPrerequisiteError as exc:
            raise typer.BadParameter(str(exc)) from exc
        _update_candidate(cid,wav_path=str(result.wav_path),status=f'rendered:{result.engine}')
        typer.echo(str(result.wav_path))

@app.command()
def analyze(generation_id: str, candidate: int | None = None):
    db.init_db(); gdir=_generation_dir(generation_id)
    intent=Intent.model_validate_json((gdir/'intent.json').read_text())
    wavs=[gdir/f'candidate_{candidate:02d}.wav'] if candidate else sorted(gdir.glob('candidate_*.wav'))
    for wav in wavs:
        write_analysis(wav)
        apath=wav.with_suffix('.analysis.json')
        idx=int(wav.stem.split('_')[1])
        analysis=json.loads(apath.read_text())
        analysis['fit']=score_fit(intent, analysis)
        apath.write_text(json.dumps(analysis, indent=2))
        with db.connect() as con:
            con.execute("UPDATE candidates SET analysis_json=?, status='analyzed' WHERE generation_id=? AND variant_index=?",(json.dumps(analysis),generation_id,idx))
        typer.echo(str(apath))

@app.command()
def select(generation_id: str, top: int = 1):
    """Rank a generation's candidates by objective fit-to-intent and show the best."""
    db.init_db()
    with db.connect() as con:
        rows=con.execute("SELECT variant_index,analysis_json FROM candidates WHERE generation_id=? AND analysis_json IS NOT NULL ORDER BY variant_index",(generation_id,)).fetchall()
    scored=[]
    for idx,analysis in rows:
        data=json.loads(analysis)
        fit=data.get('fit')
        if fit is None:
            continue
        scored.append((idx, fit))
    if not scored:
        raise typer.BadParameter(f"no analyzed candidates with fit for {generation_id}. Run analyze first.")
    ranking=rank_candidates(scored)
    for rank,(idx,fit) in enumerate(ranking[:top], start=1):
        dims=", ".join(f"{k}:{v}" for k,v in fit['dimensions'].items())
        flag="on-target" if fit['on_target'] else "off-target"
        typer.echo(f"#{rank} candidate {idx} | fit={fit['overall']} [{flag}] | {dims}")

@app.command()
def review(generation_id: str):
    db.init_db()
    with db.connect() as con:
        rows=con.execute("SELECT variant_index,id,wav_path,analysis_json,status FROM candidates WHERE generation_id=? ORDER BY variant_index",(generation_id,)).fetchall()
    for idx,cid,wav,analysis,status in rows:
        typer.echo(f"candidate {idx} | {cid} | {status} | {wav}")
        if analysis:
            data=json.loads(analysis)
            typer.echo(f"  bpm={data.get('estimated_bpm')} lufs={data.get('lufs')} sub={data.get('sub_energy_ratio')} harsh={data.get('harshness_proxy')}")
            fit=data.get('fit')
            if fit:
                typer.echo(f"  fit={fit['overall']} {'on-target' if fit['on_target'] else 'off-target'}")

@app.command()
def rate(generation_id: str, candidate: int, rating: str, reason: str = ""):
    allowed={'reject','keep','star','canonical','anti-pattern'}
    if rating not in allowed: raise typer.BadParameter(f"rating must be one of {sorted(allowed)}")
    with db.connect() as con:
        row=con.execute("SELECT id,strudel_code FROM candidates WHERE generation_id=? AND variant_index=?",(generation_id,candidate)).fetchone()
    if not row: raise typer.BadParameter('candidate not found')
    cid,code=row
    rid=db.new_id('rate')
    with db.connect() as con:
        con.execute("INSERT INTO ratings VALUES (?,?,?,?,?)",(rid,cid,rating,reason,db.now()))
    if rating in {'star','canonical','anti-pattern'}:
        _promote_to_corpus(generation_id,cid,code,rating,reason)
    typer.echo(f"rated {cid} as {rating}")

def _update_candidate(cid: str, wav_path: str | None = None, analysis_json: str | None = None, status: str | None = None):
    fields=[]; vals=[]
    if wav_path is not None: fields.append('wav_path=?'); vals.append(wav_path)
    if analysis_json is not None: fields.append('analysis_json=?'); vals.append(analysis_json)
    if status is not None: fields.append('status=?'); vals.append(status)
    if not fields: return
    vals.append(cid)
    with db.connect() as con: con.execute(f"UPDATE candidates SET {', '.join(fields)} WHERE id=?", vals)

def _promote_to_corpus(gid: str, cid: str, code: str, rating: str, reason: str):
    gdir=_generation_dir(gid); intent=Intent.model_validate_json((gdir/'intent.json').read_text())
    tier='starred' if rating=='star' else rating
    entry_id=db.new_id('corp')
    tags=list(dict.fromkeys(intent.family + intent.mood.primary + intent.mood.secondary + intent.drums.preferred_sources + intent.bass.texture))
    anti=intent.forbidden + intent.mood.avoid
    with db.connect() as con:
        con.execute("INSERT INTO corpus_entries VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",(entry_id,tier,cid,json.dumps(intent.family),json.dumps(tags),json.dumps(anti),intent.bpm-8,intent.bpm+8,intent.model_dump_json(),code,reason,db.now()))
    out=settings.corpus_root/tier/f'{entry_id}.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps({'id':entry_id,'tier':tier,'family':intent.family,'bpm_range':[intent.bpm-8,intent.bpm+8],'tags':tags,'anti_tags':anti,'intent_features':{'drums.break_density':intent.drums.break_density,'bass.sub_focus':intent.bass.sub_focus,'acid.presence':intent.acid.presence,'spectral_target.brightness':intent.spectral_target.brightness},'strudel_code':code,'notes':reason,'source_candidate_id':cid},indent=2))
