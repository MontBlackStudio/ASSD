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
uv run assd dashboard
uv run pytest -q
```

## Render engines

ASSD has explicit render engines now:

- `placeholder`: deterministic synthetic WAV renderer. This is for tests and pipeline development. It is not Strudel/SuperDirt audio.
- `superdirt`: legacy constrained renderer. It re-derives a SuperDirt event timeline from the Intent (NOT from the candidate's Strudel code) and records it. Kept as a fallback for environments without Node.
- `strudel`: real Strudel renderer. It evaluates the candidate's actual Strudel code headlessly via `@strudel/core` + `@strudel/transpiler` (mini-notation, `slice`, swing, euclid), schedules the resulting events as timetagged OSC bundles to SuperDirt for sample-accurate timing, and records the WAV. The audio matches the code you see and rate.

The Strudel engine needs the Node bridge installed once:

```bash
cd bridge && npm install
```

Generate with the real Strudel engine:

```bash
uv run assd generate "Sector 212 dark jungle, chopped amen, 162 bpm" --variants 3 --render --analyze --engine strudel
```

Check local render status:

```bash
uv run assd render-doctor
```

Generate with placeholder:

```bash
uv run assd generate "Sector 212 pirate transmission, 162 bpm, dark jungle drums, submerged acid bass" --variants 3 --render --analyze --engine placeholder
```

Generate with real SuperDirt candidate rendering:

```bash
uv run assd generate "Sector 212 pirate transmission, 162 bpm, dark jungle drums, submerged acid bass, no pads, no festival energy" --variants 3 --render --analyze --engine superdirt
```

This boots JACK dummy if needed, starts SuperDirt, compiles each candidate to constrained timed OSC events, records real WAVs, writes `candidate_XX.events.json`, applies simple peak normalization, analyzes the WAVs, and cleans up processes.

Inspect candidate event manifests:

```bash
uv run assd inspect-events <generation_id>
```

Open the mini local dashboard:

```bash
uv run assd dashboard
```

It serves the latest generations, candidates, analysis metrics, ratings, Strudel snippets, and local WAV players at `http://127.0.0.1:8765`.

`inspect-events` prints event counts, sample usage, and recipe weights from `candidate_XX.events.json`.

Generate a one-off real SuperDirt smoke WAV:

```bash
uv run assd superdirt-smoke /tmp/assd-smoke.wav --seconds 6
```

The smoke command bypasses candidates and only verifies the local audio substrate.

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
- Legacy SuperDirt render engine via constrained event adapter
- Real headless Strudel render engine (Node bridge -> timetagged OSC -> SuperDirt -> WAV)
- LUFS-based loudness normalization
- Per-candidate `.events.json` manifests with recipe weights for SuperDirt timelines
- Simple peak normalization for SuperDirt candidate WAVs
- Real SuperDirt smoke render: Python -> OSC -> SuperDirt -> WAV
- Audio analysis with librosa/pyloudnorm
- Objective fit-to-intent scoring and automatic candidate selection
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
