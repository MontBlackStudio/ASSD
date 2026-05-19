# ASSD — Algorithmic Sample & Stem Device

Local-first AI live-coding sample/loop machine.

Core loop v0.1:

natural language intent -> structured JSON -> corpus retrieval -> Strudel candidates -> render engine -> analysis -> rating -> starred/canonical entries feed corpus.

This repo intentionally starts as an ugly CLI. No UI until WAV/rating/corpus feedback works.

## Quickstart

```bash
cd /home/chris/ASSD
uv sync --dev
uv run assd db init
uv run assd expand "Sector 212 dark jungle transmission, chopped amen, submerged acid, 162 bpm, no festival energy"
uv run assd generate "Sector 212 dark jungle transmission, chopped amen, submerged acid, 162 bpm, no festival energy" --variants 3 --render --analyze
uv run pytest -q
```

## Render engines

ASSD has explicit render engines now:

- `placeholder`: deterministic synthetic WAV renderer. This is for tests and pipeline development. It is not Strudel/SuperDirt audio.
- `superdirt`: real renderer boundary. It checks prerequisites and refuses to fake success when `sclang`/`scsynth` are missing.

Check local render status:

```bash
uv run assd render-doctor
```

Generate with placeholder:

```bash
uv run assd generate "Sector 212 pirate transmission, 162 bpm, dark jungle drums, submerged acid bass" --variants 3 --render --analyze --engine placeholder
```

Generate a real SuperDirt smoke WAV:

```bash
uv run assd superdirt-smoke /tmp/assd-smoke.wav --seconds 6
```

This boots JACK dummy if needed, starts SuperDirt, sends minimal OSC events, records a real WAV, analyzes it, and cleans up processes.

Setup docs:

- `docs/SETUP_SUPERDIRT.md`
- `docs/ROUND_02_PLAN.md`
- `docs/ROUND_02_REPORT.md`

## Current status

Implemented:

- Python/uv CLI
- Pydantic intent schema
- SQLite generation/candidate/rating/corpus tables
- Local deterministic intent expander
- Filesystem corpus with canonical/accepted/rejected tiers
- Metadata ranker
- Deterministic Strudel candidate generator
- Placeholder render engine
- SuperDirt render engine boundary/doctor
- Real SuperDirt smoke render: Python -> OSC -> SuperDirt -> WAV
- Audio analysis with librosa/pyloudnorm
- Rating and corpus feedback
- Tests

Not implemented yet:

- Claude intent expansion adapter
- Hermes/local LLM Strudel generator
- Real Strudel -> SuperDirt -> WAV renderer
- Demucs stems
- CLAP embeddings
- DuckDB/FAISS vector search
- MCP integration
- UI
