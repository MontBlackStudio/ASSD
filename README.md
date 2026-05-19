# ASSD — Algorithmic Sample & Stem Device

Local-first AI live-coding sample/loop machine.

Core loop v0.1:

natural language intent -> structured JSON -> corpus retrieval -> Strudel candidates -> render placeholder/SuperDirt adapter -> analysis -> rating -> starred/canonical entries feed corpus.

This repo intentionally starts as an ugly CLI. No UI until WAV/rating/corpus feedback works.

## Quickstart

```bash
cd /home/chris/ASSD
uv sync --dev
uv run assd db init
uv run assd expand "Sector 212 dark jungle transmission, chopped amen, submerged acid, 162 bpm, no festival energy"
uv run assd generate "Sector 212 dark jungle transmission, chopped amen, submerged acid, 162 bpm, no festival energy" --variants 3
uv run pytest
```

## Current render status

`assd render` has a deterministic placeholder WAV renderer so the library/analyze/rating loop can be developed without blocking on SuperDirt. Real SuperDirt headless rendering is the next spike.
