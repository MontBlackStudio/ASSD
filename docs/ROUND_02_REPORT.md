# ASSD Round 02 Report

Date: 2026-05-18

## Summary

Round 02 moved ASSD from a single hardcoded placeholder renderer to a render-engine architecture with explicit SuperDirt diagnostics. Real SuperDirt rendering is not active yet because this machine does not currently have `sclang` or `scsynth`, and sudo package installation requires Chris' password.

This is good progress: the system now knows the difference between a test render and a real render. No fake success.

## Environment audit

Machine:

- Ubuntu 24.04.4 LTS Noble
- Kernel: 6.17.0-23-generic
- Python managed through uv in `/home/chris/ASSD/.venv`
- Node present: `/home/chris/.nvm/versions/node/v22.22.2/bin/node`
- npm present: `/home/chris/.nvm/versions/node/v22.22.2/bin/npm`
- PipeWire present: `/usr/bin/pipewire`

Missing:

- `sclang`
- `scsynth`
- `jackd`

Package availability:

- `supercollider`: available from Ubuntu noble/universe, candidate `1:3.13.0+repack-1ubuntu3`
- `supercollider-server`: available
- `supercollider-language`: available

Install blocked because the first apt attempt hit an interrupted dpkg state, then sudo password was no longer available to the agent:

```text
E: dpkg was interrupted, you must manually run 'sudo dpkg --configure -a' to correct the problem.
sudo: a password is required
```

Chris then ran `sudo dpkg --configure -a`, which completed Cursor setup, but SuperCollider packages are still not installed. The next manual command is:

```bash
cd /home/chris/ASSD
./scripts/install_supercollider.sh
```

## Code added

New files:

- `assd/render/base.py`
- `assd/render/placeholder_engine.py`
- `assd/render/superdirt.py`
- `assd/render/sc_templates/render_loop.scd`
- `tests/test_render_doctor.py`
- `docs/ROUND_02_PLAN.md`
- `docs/SETUP_SUPERDIRT.md`
- `docs/ROUND_02_REPORT.md`

Modified:

- `assd/cli.py`

## CLI changes

New command:

```bash
uv run assd render-doctor
```

It reports local render prerequisites as JSON.

`generate` now accepts:

```bash
uv run assd generate "..." --render --engine placeholder
uv run assd generate "..." --render --engine superdirt
```

`render` now accepts:

```bash
uv run assd render <generation_id> --engine placeholder
uv run assd render <generation_id> --engine superdirt
```

Current `superdirt` behavior:

- Checks for `sclang` and `scsynth`.
- Fails loudly with install instructions if missing.
- Does not fake a WAV.

## Verification performed

Render doctor output:

```json
{
  "sclang": null,
  "scsynth": null,
  "node": "/home/chris/.nvm/versions/node/v22.22.2/bin/node",
  "npm": "/home/chris/.nvm/versions/node/v22.22.2/bin/npm",
  "pipewire": "/usr/bin/pipewire"
}
```

SuperDirt engine failure was tested and correctly produced:

```text
SuperDirt renderer is not ready. Missing: sclang, scsynth.
```

## Important note

A network/npm package discovery command was blocked by the environment and was not retried. That means Strudel package strategy remains unconfirmed. Next round should inspect Strudel options only after the SuperCollider base exists.

## Next step

Manual install required:

```bash
sudo apt update
sudo apt install supercollider supercollider-server supercollider-language jackd
```

Then:

```bash
cd /home/chris/ASSD
uv run assd render-doctor
sclang /home/chris/ASSD/assd/render/sc_templates/render_loop.scd
```

If the template boots SuperDirt, the next code slice is:

`feat: implement SuperDirt render process manager`

That slice should start a controlled `sclang` process, wait for the `ASSD: SuperDirt started` log, evaluate/bridge the Strudel pattern, record fixed duration WAV, then exit.
