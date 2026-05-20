from __future__ import annotations

import os
import socket
import struct
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

from assd.render.events import DirtEvent, event_to_osc_args


class SuperDirtSmokeError(RuntimeError):
    pass


@dataclass
class SmokeResult:
    wav_path: Path
    log: str
    duration_seconds: float
    jack_started: bool


def _osc_pad(data: bytes) -> bytes:
    return data + (b"\0" * ((4 - (len(data) % 4)) % 4))


def _osc_string(value: str) -> bytes:
    return _osc_pad(value.encode("utf-8") + b"\0")


def build_osc_message(address: str, args: list[str | int | float]) -> bytes:
    tags = "," + "".join("s" if isinstance(a, str) else "i" if isinstance(a, int) else "f" for a in args)
    payload = [_osc_string(address), _osc_string(tags)]
    for arg in args:
        if isinstance(arg, str):
            payload.append(_osc_string(arg))
        elif isinstance(arg, int):
            payload.append(struct.pack(">i", arg))
        else:
            payload.append(struct.pack(">f", float(arg)))
    return b"".join(payload)


_NTP_DELTA = 2208988800  # seconds between 1900-01-01 and the Unix epoch


def _ntp_timetag(unix_time: float) -> bytes:
    seconds = int(unix_time) + _NTP_DELTA
    fraction = int((unix_time - int(unix_time)) * (1 << 32))
    return struct.pack(">II", seconds & 0xFFFFFFFF, fraction & 0xFFFFFFFF)


def build_osc_bundle(timetag_unix: float, messages: list[bytes]) -> bytes:
    parts = [_osc_string("#bundle"), _ntp_timetag(timetag_unix)]
    for message in messages:
        parts.append(struct.pack(">i", len(message)))
        parts.append(message)
    return b"".join(parts)


def controls_to_osc_args(controls: dict, cps: float, cycle: float, delta: float) -> list[str | int | float]:
    """Map a Strudel hap control dict to SuperDirt /dirt/play key/value args."""
    args: list[str | int | float] = []
    if "orbit" not in controls:
        args.extend(["orbit", 0])
    for key, value in controls.items():
        if key.startswith("_") or value is None:
            continue
        name = "note" if key == "n" else key
        if name == "orbit":
            args.extend(["orbit", int(value)])
        elif isinstance(value, str):
            args.extend([name, value])
        else:
            args.extend([name, float(value)])
    args.extend(["cps", float(cps), "cycle", float(cycle), "delta", float(delta)])
    return args


def send_dirt_args(port: int, args: list[str | int | float]) -> None:
    msg = build_osc_message("/dirt/play", args)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.sendto(msg, ("127.0.0.1", port))
    finally:
        sock.close()


def send_dirt_bundle(port: int, timetag_unix: float, args: list[str | int | float]) -> None:
    bundle = build_osc_bundle(timetag_unix, [build_osc_message("/dirt/play", args)])
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.sendto(bundle, ("127.0.0.1", port))
    finally:
        sock.close()


def send_dirt_play(port: int, sample: str = "bd", orbit: int = 0, gain: float = 1.0, speed: float = 1.0) -> None:
    # SuperDirt expects OSC address /dirt/play with arbitrary key/value pairs.
    # Minimal sample event: orbit, s, gain, speed, cps, cycle, delta.
    args: list[str | int | float] = [
        "orbit", orbit,
        "s", sample,
        "gain", gain,
        "speed", speed,
        "cps", 0.5,
        "cycle", 0.0,
        "delta", 0.25,
    ]
    send_dirt_args(port, args)


def _jack_running() -> bool:
    proc = subprocess.run(["bash", "-lc", "command -v jack_lsp >/dev/null 2>&1 && jack_lsp >/dev/null 2>&1"], timeout=5)
    return proc.returncode == 0


def _run_recording_session(out_path: Path, seconds: float, port: int, playback) -> SmokeResult:
    out_path = out_path.expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        out_path.unlink()

    jack_proc: subprocess.Popen | None = None
    jack_started = False
    if not _jack_running():
        jack_proc = subprocess.Popen(
            ["jackd", "-d", "dummy", "-r", "48000", "-p", "1024"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        jack_started = True
        time.sleep(2)
        if jack_proc.poll() is not None:
            raise SuperDirtSmokeError("jackd dummy exited before SuperDirt render could start")

    env = os.environ.copy()
    env["ASSD_RENDER_OUT"] = str(out_path)
    env["ASSD_RENDER_SECONDS"] = str(seconds)
    env["ASSD_SUPERDIRT_PORT"] = str(port)

    script = Path(__file__).resolve().parent / "sc_templates" / "render_record.scd"
    proc = subprocess.Popen(
        ["sclang", str(script)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        env=env,
        bufsize=1,
    )

    log_lines: list[str] = []
    ready = False
    try:
        start = time.time()
        assert proc.stdout is not None
        while time.time() - start < 45:
            line = proc.stdout.readline()
            if line:
                log_lines.append(line)
                if "ASSD_RENDER_READY" in line:
                    ready = True
                    break
            elif proc.poll() is not None:
                break
        if not ready:
            raise SuperDirtSmokeError("sclang did not reach ASSD_RENDER_READY. Log:\n" + "".join(log_lines[-80:]))

        playback(port)

        try:
            remaining = max(5, int(seconds + 10))
            tail, _ = proc.communicate(timeout=remaining)
            if tail:
                log_lines.append(tail)
        except subprocess.TimeoutExpired:
            proc.kill()
            tail, _ = proc.communicate(timeout=5)
            if tail:
                log_lines.append(tail)
            raise SuperDirtSmokeError("sclang timed out after recording. Log:\n" + "".join(log_lines[-120:]))

        if proc.returncode not in (0, None):
            raise SuperDirtSmokeError(f"sclang exited with {proc.returncode}. Log:\n" + "".join(log_lines[-120:]))
        if not out_path.exists() or out_path.stat().st_size < 1024:
            raise SuperDirtSmokeError("Expected WAV was not created or is too small. Log:\n" + "".join(log_lines[-120:]))
        return SmokeResult(out_path, "".join(log_lines), seconds, jack_started)
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        if jack_started and jack_proc is not None and jack_proc.poll() is None:
            jack_proc.terminate()
            try:
                jack_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                jack_proc.kill()


def run_superdirt_render(out_path: Path, events: list[DirtEvent], seconds: float, bpm: float = 135.0, port: int = 57120) -> SmokeResult:
    if not events:
        raise SuperDirtSmokeError("SuperDirt render received zero events")
    seconds = max(seconds, max(event.time_seconds for event in events) + 1.0)
    port_cps = 1.0 / (60.0 / bpm * 4.0)

    def playback(active_port: int) -> None:
        started = time.monotonic()
        for event in sorted(events, key=lambda item: item.time_seconds):
            wait = event.time_seconds - (time.monotonic() - started)
            if wait > 0:
                time.sleep(wait)
            send_dirt_args(active_port, event_to_osc_args(event, port_cps=port_cps))

    return _run_recording_session(out_path, seconds, port, playback)


def run_superdirt_smoke(out_path: Path, seconds: float = 6.0, port: int = 57120) -> SmokeResult:
    def playback(active_port: int) -> None:
        # Send a tiny 4-on-the-floor-ish burst while SC records.
        samples = ["bd", "bd", "sn", "bd", "bd", "cp", "bd", "bd"]
        for sample in samples:
            send_dirt_play(port=active_port, sample=sample, gain=1.05 if sample == "bd" else 0.85)
            time.sleep(0.35)

    return _run_recording_session(out_path, seconds, port, playback)
