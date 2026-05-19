# SuperDirt / SuperCollider Setup for ASSD

Current machine status from 2026-05-18 audit:

- OS: Ubuntu 24.04.4 LTS Noble
- `sclang`: missing
- `scsynth`: missing
- `pipewire`: present at `/usr/bin/pipewire`
- `node`: present at `/home/chris/.nvm/versions/node/v22.22.2/bin/node`
- `npm`: present at `/home/chris/.nvm/versions/node/v22.22.2/bin/npm`
- `sudo -n true`: blocked because password is required

## Current ASSD behavior

ASSD now has render engines:

- `placeholder`: deterministic synthetic WAV renderer; used for tests and library pipeline development.
- `superdirt`: real renderer boundary; currently fails cleanly until `sclang` and `scsynth` exist.

Check machine status:

```bash
cd /home/chris/ASSD
uv run assd render-doctor
```

Expected current output:

```json
{
  "sclang": null,
  "scsynth": null,
  "node": "/home/chris/.nvm/versions/node/v22.22.2/bin/node",
  "npm": "/home/chris/.nvm/versions/node/v22.22.2/bin/npm",
  "pipewire": "/usr/bin/pipewire"
}
```

## Install SuperCollider on Ubuntu

Run manually in a real terminal because sudo requires Chris' password.

If apt says `dpkg was interrupted`, run:

```bash
sudo dpkg --configure -a
```

Then either run the helper script:

```bash
cd /home/chris/ASSD
./scripts/install_supercollider.sh
```

Or run the commands directly:

```bash
sudo apt update
sudo apt install -y supercollider supercollider-server supercollider-language jackd
```

Then verify:

```bash
command -v sclang
command -v scsynth
sclang -v
scsynth -v
```

## Install SuperDirt

ASSD includes a non-interactive install script:

```bash
cd /home/chris/ASSD
sclang scripts/install_superdirt.scd
```

Verify the class is visible:

```bash
sclang scripts/check_superdirt.scd
```

Expected:

```text
ASSD: SuperDirt class exists
```

Manual equivalent: start `sclang` and run:

```supercollider
Quarks.checkForUpdates({Quarks.install("SuperDirt", "v1.7.5"); thisProcess.recompile})
```

Alternative generic install:

```supercollider
Quarks.install("SuperDirt");
thisProcess.recompile;
```

Then test boot with the scaffold template:

```bash
./scripts/test_superdirt_boot.sh
```

Expected logs should include:

```text
ASSD_BOOT_TEST: server booted
ASSD_BOOT_TEST: SuperDirt started on port 57120
ASSD_BOOT_TEST: exiting
```

For a long-lived manual SuperDirt process, run:

```bash
jackd -d dummy -r 48000 -p 1024
sclang /home/chris/ASSD/assd/render/sc_templates/render_loop.scd
```

## Next implementation target

Once `sclang` and `scsynth` exist, implement the actual bridge:

1. Boot SuperDirt via `render_loop.scd`.
2. Evaluate Strudel candidate headlessly.
3. Send OSC/Tidal-style messages to SuperDirt.
4. Record exactly N seconds to WAV.
5. Exit cleanly.

Until then, do not delete the placeholder engine. It is the test harness.
