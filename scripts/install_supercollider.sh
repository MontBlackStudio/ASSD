#!/usr/bin/env bash
set -euo pipefail

# ASSD SuperCollider/SuperDirt installer.
# Run manually because sudo requires Chris' password in an interactive terminal.

sudo dpkg --configure -a
sudo apt update
sudo apt install -y supercollider supercollider-server supercollider-language jackd

printf '\n== versions ==\n'
command -v sclang
command -v scsynth
sclang -v || true
scsynth -v || true

cat <<'MSG'

Next: install SuperDirt inside sclang:

  sclang

Then paste:

  Quarks.install("SuperDirt");
  thisProcess.recompile;
  0.exit;

After that run:

  cd /home/chris/ASSD
  uv run assd render-doctor
  sclang /home/chris/ASSD/assd/render/sc_templates/render_loop.scd

MSG
