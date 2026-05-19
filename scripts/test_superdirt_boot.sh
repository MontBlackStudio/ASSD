#!/usr/bin/env bash
set -euo pipefail

# Headless SuperDirt boot smoke test for ASSD.
# Starts JACK dummy if no JACK server is reachable, then runs the SC boot test.

ROOT="/home/chris/ASSD"
JACK_STARTED=0

cleanup() {
  if [[ "${JACK_STARTED}" == "1" && -n "${JACK_PID:-}" ]]; then
    kill "${JACK_PID}" >/dev/null 2>&1 || true
  fi
}
trap cleanup EXIT

if ! jack_lsp >/dev/null 2>&1; then
  jackd -d dummy -r 48000 -p 1024 >/tmp/assd-jackd.log 2>&1 &
  JACK_PID=$!
  JACK_STARTED=1
  sleep 2
fi

timeout 45s sclang "$ROOT/assd/render/sc_templates/boot_test.scd" | tee /tmp/assd-superdirt-boot-test.log

grep -q "ASSD_BOOT_TEST: SuperDirt started on port 57120" /tmp/assd-superdirt-boot-test.log
