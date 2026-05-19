# ASSD Round 03 Report — SuperDirt Installed + Headless Boot Proven

Date: 2026-05-18

## Summary

Chris installed the Ubuntu SuperCollider packages after fixing dpkg. ASSD verified that `sclang` and `scsynth` are now present. The initial `render_loop.scd` failed because `SuperDirt` was not installed as a Quark yet.

ASSD then installed SuperDirt non-interactively via `sclang scripts/install_superdirt.scd`, verified the `SuperDirt` class exists, and proved SuperDirt can boot headlessly using JACK dummy.

This is the first real audio-substrate milestone. SuperDirt exists and can listen on port 57120 without GUI.

## Verified commands/results

Render doctor now reports:

```json
{
  "sclang": "/usr/bin/sclang",
  "scsynth": "/usr/bin/scsynth",
  "node": "/home/chris/.nvm/versions/node/v22.22.2/bin/node",
  "npm": "/home/chris/.nvm/versions/node/v22.22.2/bin/npm",
  "pipewire": "/usr/bin/pipewire",
  "sclang_version": "sclang 3.13.0 (Built from  '' [na])",
  "scsynth_version": "scsynth 3.13.0 (Built from  '' [na])"
}
```

SuperDirt install:

```bash
sclang /home/chris/ASSD/scripts/install_superdirt.scd
```

Installed Quarks:

- SuperDirt
- Vowel
- Dirt-Samples

Class check:

```bash
sclang /home/chris/ASSD/scripts/check_superdirt.scd
```

Expected and observed:

```text
ASSD: SuperDirt class exists
```

Headless boot test:

```bash
./scripts/test_superdirt_boot.sh
```

Expected and observed:

```text
ASSD_BOOT_TEST: server booted
SuperDirt: listening on port 57120
ASSD_BOOT_TEST: SuperDirt started on port 57120
ASSD_BOOT_TEST: exiting
```

## Important implementation finding

Running `sclang render_loop.scd` directly without a JACK server caused SC/JACK to fail against the physical ALSA device:

```text
ALSA: Cannot open PCM device alsa_pcm for playback
Cannot initialize driver
could not initialize audio.
```

Starting JACK with dummy driver fixes headless boot:

```bash
jackd -d dummy -r 48000 -p 1024
```

The boot test script now starts JACK dummy automatically when needed.

## Warnings observed

These are not blockers for the next spike:

```text
Couldn't set realtime scheduling priority 1: Operation not permitted
SC3-Plugins not found
Dirt could not load some synths from default-synths.scd, because sc3plugins are necessary and missing.
```

Meaning:

- Realtime scheduling is not enabled for the user. Fine for prototype/headless render.
- SC3 plugins are missing. Some optional synths will not load, but sample banks and core SuperDirt boot work.

## Files added

- `scripts/install_superdirt.scd`
- `scripts/check_superdirt.scd`
- `scripts/test_superdirt_boot.sh`
- `assd/render/sc_templates/boot_test.scd`
- `docs/ROUND_03_REPORT.md`

## Next step

Now the blocker moves from installation to rendering architecture:

`feat: implement SuperDirt process manager`

Concrete scope:

1. Python starts JACK dummy if needed.
2. Python starts `sclang` with an ASSD render script.
3. Wait for `SuperDirt: listening on port 57120`.
4. Send a minimal OSC event directly to SuperDirt, bypassing Strudel at first.
5. Record fixed duration WAV.
6. Exit cleanly.

Do not jump straight to Strudel. First prove: Python -> OSC -> SuperDirt -> WAV.
