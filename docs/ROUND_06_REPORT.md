# ROUND 06 REPORT — Candidate manifests, differentiation, and gain staging

## Goal

Make the constrained SuperDirt candidate renderer more useful before touching full Strudel runtime.

Target improvements:

1. Save inspectable event manifests per candidate.
2. Increase candidate differentiation.
3. Prevent unusably quiet or too-hot renders with simple peak normalization.
4. Verify the normal ASSD CLI still generates real WAVs end-to-end.

## Result

Success.

ASSD now writes a `.events.json` file next to every SuperDirt-rendered candidate WAV, creates more distinct event timelines per variant, and applies conservative peak normalization after recording.

## Implemented

### Event manifests

Updated:

```text
assd/render/events.py
```

New functions:

```python
event_manifest(intent, events, variant_index)
write_event_manifest(path, intent, events, variant_index)
```

Each SuperDirt candidate now writes:

```text
candidate_01.events.json
candidate_02.events.json
candidate_03.events.json
```

Manifest contains:

- `variant_index`
- `bpm`
- `duration_seconds`
- `event_count`
- `sample_counts`
- full ordered event timeline

### Candidate differentiation

The event adapter now varies by `variant_index` and candidate seed:

- break source rotation: `amen`, `breaks125`, `jvbass`
- break density/timing offset per variant
- bass timing/cutoff variation
- stronger drum gain staging
- stronger acid signal gain

This is still primitive, but no longer “three almost identical smoke files.”

### Peak normalization

New file:

```text
assd/render/postprocess.py
```

New function:

```python
normalize_peak(path, target_peak=0.9)
```

The SuperDirt engine applies it after recording. It can raise quiet files or attenuate too-hot float renders to a safer peak target.

This is not mastering. It is only sample usability hygiene.

### SuperDirt engine details

Updated:

```text
assd/render/superdirt.py
```

Render details now include:

```json
{
  "event_manifest_path": ".../candidate_01.events.json",
  "normalization": {
    "applied": true,
    "input_peak": 1.0146,
    "target_peak": 0.9,
    "gain_multiplier": 0.887,
    "output_peak": 0.9
  }
}
```

## Tests

Added:

```text
tests/test_superdirt_round06.py
```

Full suite:

```bash
uv run pytest -q
```

Observed:

```text
15 passed in 1.54s
```

## End-to-end verification

Command:

```bash
uv run assd generate "Sector 212 pirate transmission, 162 bpm, dark jungle drums, submerged acid bass, no pads, no festival energy" --variants 3 --render --analyze --engine superdirt
```

Generation:

```text
gen_c76d91bf8e69
```

Produced:

```text
data/renders/gen_c76d91bf8e69/candidate_01.wav
data/renders/gen_c76d91bf8e69/candidate_02.wav
data/renders/gen_c76d91bf8e69/candidate_03.wav

data/renders/gen_c76d91bf8e69/candidate_01.events.json
data/renders/gen_c76d91bf8e69/candidate_02.events.json
data/renders/gen_c76d91bf8e69/candidate_03.events.json
```

Review output:

```text
candidate 1 | analyzed | bpm=80.36  lufs=-22.08  sub=0.5222  harsh=0.0053
candidate 2 | analyzed | bpm=130.81 lufs=-12.99  sub=0.086   harsh=0.2812
candidate 3 | analyzed | bpm=122.28 lufs=-15.61  sub=0.478   harsh=0.0045
```

Peak / meanabs verification:

```text
candidate_01.wav peak 0.9129 meanabs 0.03322
candidate_02.wav peak 0.9000 meanabs 0.20455
candidate_03.wav peak 0.9000 meanabs 0.19364
```

Event manifest summary:

```text
candidate_01.events.json 117 {'amen': 73, 'bd': 16, 'cp': 8, 'jvbass': 8, 'sawtooth': 4, 'sn': 8}
candidate_02.events.json 132 {'bd': 16, 'breaks125': 88, 'cp': 8, 'jvbass': 8, 'sawtooth': 4, 'sn': 8}
candidate_03.events.json 135 {'bd': 16, 'cp': 8, 'jvbass': 99, 'sawtooth': 4, 'sn': 8}
```

Process cleanup:

```text
no residual sclang/scsynth/jackd processes
```

## Honest limits

- Candidate 2 is much harsher/brighter than candidate 1/3. That may be useful as contrast, but it needs taste filtering.
- Candidate 1 is still lower energy than 2/3.
- This is still a constrained Python event adapter, not Strudel runtime.
- The next real music-improving layer is pattern grammar, not more infrastructure.

## Next slice

Build a tiny pattern grammar layer before full Strudel runtime:

1. Add named recipes: `amen_pressure`, `submerged_bass`, `acid_signal`, `radio_fog`, `industrial_skeleton`.
2. Let intent/corpus ranking select recipe weights.
3. Persist recipe metadata into `.events.json`.
4. Add a CLI `events` or `inspect-events` command to print candidate event summaries.
5. Then decide whether to bridge real Strudel or compile ASSD's Strudel-like subset internally.

Current truth:

```text
ASSD now produces real candidate WAVs with inspectable event manifests, audible variant differences, and basic gain hygiene.
```
