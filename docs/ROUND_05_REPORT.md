# ROUND 05 REPORT — Generated candidates render to real SuperDirt WAVs

## Goal

Move beyond `superdirt-smoke` and make ASSD candidates render through the normal pipeline:

```bash
uv run assd generate "Sector 212 pirate transmission, 162 bpm, dark jungle drums, submerged acid bass, no pads, no festival energy" --variants 3 --render --analyze --engine superdirt
```

## Result

Success. ASSD can now generate candidates, compile each candidate/intent pair into a constrained SuperDirt event sequence, render real WAVs, analyze them, and show them in `review`.

This is still not full Strudel runtime. It is a deliberate intermediate adapter:

```text
Intent + candidate seed -> deterministic SuperDirt events -> OSC /dirt/play -> SuperCollider recording -> WAV
```

That keeps the spine real while avoiding a premature Strudel-headless integration.

## Implemented

### Event adapter

New file:

```text
assd/render/events.py
```

Key pieces:

- `DirtEvent` dataclass
- `build_superdirt_events(intent, candidate_code, variant_index)`
- `event_to_osc_args(event, port_cps)`

The adapter currently generates:

- chopped jungle/break events (`amen`, `breaks125`, `jvbass` depending on intent/seed)
- kick/snare/clap skeleton
- bass events when `intent.bass.presence` is high
- acid/sawtooth signal events when `intent.acid.presence` is high
- no pads when prompt/intent forbids them

### Reusable render session

Updated:

```text
assd/render/smoke.py
```

The old smoke path now shares the same recording session machinery with candidate rendering.

New function:

```python
run_superdirt_render(out_path, events, seconds, port=57120)
```

It:

- starts JACK dummy if needed
- starts `sclang render_record.scd`
- waits for `ASSD_RENDER_READY`
- schedules timed OSC events from Python
- records WAV
- validates output size
- cleans up processes

### SuperDirt engine now renders

Updated:

```text
assd/render/superdirt.py
```

`SuperDirtRenderEngine.render(...)` no longer raises `NotImplementedError`.

It now:

- checks prerequisites
- extracts candidate variant index from output path
- builds constrained events
- calls `run_superdirt_render(...)`
- returns `RenderResult(engine="superdirt")`

Render details include:

```json
{
  "adapter": "constrained-superdirt-events",
  "warning": "Not full Strudel runtime yet; deterministic Intent/Candidate -> SuperDirt event adapter.",
  "variant_index": 1,
  "event_count": 105,
  "duration_seconds": 12.851851851851851,
  "jack_started": true
}
```

## Tests

Added:

```text
tests/test_superdirt_events.py
tests/test_superdirt_engine.py
```

Full suite:

```bash
uv run pytest -q
```

Observed:

```text
11 passed in 1.53s
```

## End-to-end smoke

Command:

```bash
uv run assd generate "Sector 212 pirate transmission, 162 bpm, dark jungle drums, submerged acid bass, no pads, no festival energy" --variants 3 --render --analyze --engine superdirt
```

Generation:

```text
gen_af9d522984c9
```

Produced:

```text
data/renders/gen_af9d522984c9/candidate_01.wav
data/renders/gen_af9d522984c9/candidate_02.wav
data/renders/gen_af9d522984c9/candidate_03.wav
```

File verification:

```text
candidate_01.wav: RIFF WAVE audio, IEEE Float, stereo 48000 Hz
candidate_02.wav: RIFF WAVE audio, IEEE Float, stereo 48000 Hz
candidate_03.wav: RIFF WAVE audio, IEEE Float, stereo 48000 Hz
```

Sample verification:

```text
candidate_01.wav shape (616448, 2) sr 48000 maxabs 0.0612848624587059 meanabs 0.0033977309647918994
candidate_02.wav shape (616448, 2) sr 48000 maxabs 0.0612848624587059 meanabs 0.0033977309647918994
candidate_03.wav shape (616448, 2) sr 48000 maxabs 0.0612848624587059 meanabs 0.0033977309647918994
```

The three WAV hashes differ, so the renders are distinct files:

```text
baa3e09dcab5440745cf08438b7711928bcc81d7d8f178e24e569fe62b512367  candidate_01.wav
66642c4a26b320346290bc2e9085dd54567ffef1f632ca13c1d1287530e877c2  candidate_02.wav
908af1a83c448ad7af012b16eb772ab4e16a02d8f11466acf9b3212902ff0642  candidate_03.wav
```

Review output:

```text
candidate 1 | analyzed | bpm=80.36 lufs=-45.86 sub=0.4859 harsh=0.0338
candidate 2 | analyzed | bpm=80.36 lufs=-45.86 sub=0.4859 harsh=0.0338
candidate 3 | analyzed | bpm=80.36 lufs=-45.86 sub=0.4859 harsh=0.0338
```

Process cleanup verified:

```text
no residual sclang/scsynth/jackd processes
```

## Honest limits

- The adapter is musically primitive.
- Metrics are very close across candidates; variation exists at file/hash level, but the current event vocabulary is still too narrow.
- It is quiet: about `-45.86 LUFS` in this run. That is acceptable for infrastructure proof but not final sample-library level.
- This is not Strudel evaluation yet.

## Next slice

Improve musical usefulness before Strudel runtime:

1. Save per-candidate event manifests for inspection/debugging.
2. Increase candidate differentiation: different break source, density, mute patterns, bass/acid timing, gain staging.
3. Add render normalization or a simple post-gain target so outputs are not absurdly quiet.
4. Then evaluate Strudel headless bridge.

Current truth:

```text
ASSD can now render generated candidates to real SuperDirt WAVs through the normal CLI spine.
```
