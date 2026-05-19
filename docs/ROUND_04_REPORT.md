# ASSD Round 04 Report — Python to SuperDirt to Real WAV

Date: 2026-05-18

## Summary

Round 04 proved the first real ASSD audio render path:

Python -> JACK dummy -> sclang/SuperDirt -> OSC `/dirt/play` events -> SuperCollider recording -> WAV -> ASSD analysis.

This is not Strudel yet. That is intentional. The core substrate is now proven independently.

## New command

```bash
cd /home/chris/ASSD
uv run assd superdirt-smoke /tmp/assd-smoke.wav --seconds 6
```

Observed output:

```json
{
  "wav_path": "/tmp/assd-smoke.wav",
  "duration_seconds": 6.0,
  "jack_started": true,
  "bytes": 2302040,
  "analysis_path": "/tmp/assd-smoke.analysis.json",
  "analysis": {
    "duration_sec": 5.995,
    "sample_rate": 48000,
    "estimated_bpm": 85.23,
    "lufs": -26.88,
    "peak_dbfs": -8.09,
    "spectral_centroid_mean": 537.55,
    "spectral_bandwidth_mean": 1298.48,
    "rms": 0.0446,
    "zero_crossing_rate": 0.005,
    "transient_density": 0.017,
    "sub_energy_ratio": 0.4106,
    "low_mid_ratio": 0.3494,
    "harshness_proxy": 0.06
  }
}
```

File verification:

```text
/tmp/assd-smoke.wav: RIFF (little-endian) data, WAVE audio, IEEE Float, stereo 48000 Hz
shape (287744, 2) sr 48000 maxabs 0.3940306007862091 meanabs 0.015496568804084357
```

No lingering `sclang`, `scsynth`, or `jackd` processes remained after the command.

## Files added

- `assd/render/sc_templates/render_record.scd`
- `assd/render/smoke.py`
- `tests/test_osc_message.py`
- `docs/ROUND_04_PLAN.md`
- `docs/ROUND_04_REPORT.md`

Modified:

- `assd/cli.py`
- `README.md`

## Technical notes

SuperDirt listens for OSC messages at:

```text
/dirt/play
```

with arbitrary key/value pairs. The smoke renderer sends:

```text
orbit 0
s bd/sn/cp
gain
speed
cps
cycle
delta
```

ASSD implements a tiny OSC encoder in Python instead of adding a dependency. It supports strings, ints, and floats, enough for the smoke path.

The SC render script reads environment variables:

```text
ASSD_RENDER_OUT
ASSD_RENDER_SECONDS
ASSD_SUPERDIRT_PORT
```

Then it:

1. boots SuperCollider server
2. loads SuperDirt and samples
3. starts SuperDirt on port 57120
4. starts recording
5. prints `ASSD_RENDER_READY`
6. records for N seconds
7. stops recording and exits

Python waits for `ASSD_RENDER_READY` before sending OSC events.

## Tests

```bash
uv run pytest -q
```

Result:

```text
8 passed
```

## Current ASSD status

Proven:

- Local CLI spine
- Structured intents
- Corpus/ranker
- Strudel-ish candidate file generation
- Placeholder renderer for tests
- SuperDirt installation
- Headless SuperDirt boot
- Python-managed SuperDirt smoke render to real WAV
- Audio analysis on real SuperDirt WAV

Not yet proven:

- Strudel candidate -> SuperDirt render
- Musical pattern scheduling from generated code
- Batch render of candidates through real SuperDirt
- Stems/CLAP/vector library

## Next step

Now move from smoke events to generated candidate rendering.

Correct next slice:

`feat: render generated candidates through SuperDirt subset adapter`

Do not attempt full Strudel runtime yet. First build a constrained adapter that maps ASSD candidate intent/code metadata to OSC event sequences:

1. Parse or ignore current Strudel-ish code for v0.
2. Use intent fields to schedule a deterministic break/kick/snare burst.
3. Render each candidate through the proven SuperDirt process manager.
4. Store WAV path and analysis in existing generation/candidate DB.

After that, inspect actual Strudel headless options.

Why this order: we now know SuperDirt recording works. The next unknown is pattern/event scheduling, not audio infrastructure.
