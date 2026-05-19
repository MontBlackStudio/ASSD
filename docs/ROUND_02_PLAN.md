# ASSD Round 02 Plan — Render Adapter Spike

Date: 2026-05-18

## Goal

Advance ASSD without breaking the working v0.1 spine. The target is not full Strudel/SuperDirt production rendering yet; the target is to make rendering pluggable, expose real environment diagnostics, and get as close as possible to a real SuperCollider/SuperDirt render path.

## Constraints

- Keep existing placeholder renderer because it keeps tests and offline development stable.
- Do not contaminate curated corpus with placeholder smoke-test output.
- Do not pretend SuperDirt works unless `sclang`/`scsynth` and boot scripts actually run.
- Prefer clear adapter seams over magical shell hacks.

## Tasks

1. Audit local environment:
   - OS/package manager
   - `sclang`
   - `scsynth`
   - Node/npm/bun availability
   - whether sudo apt is usable non-interactively

2. Add render abstraction:
   - `assd/render/base.py`
   - `assd/render/superdirt.py`
   - CLI option `--engine placeholder|superdirt`
   - friendly failure if real engine prerequisites are missing

3. Add SuperCollider template/documentation:
   - `assd/render/sc_templates/render_loop.scd`
   - document exact install/run commands

4. Improve docs:
   - README current status
   - `docs/SETUP_SUPERDIRT.md`
   - `docs/ROUND_02_REPORT.md`

5. Verify:
   - `uv run pytest -q`
   - placeholder generate/render/analyze still works
   - superdirt engine fails cleanly if deps absent or reports version if present

## Definition of done

Round 02 is done when ASSD has a stable render adapter boundary, tests pass, docs explain exact current state, and the next action is reduced to a concrete SuperCollider/SuperDirt install/boot problem rather than vague architecture.
