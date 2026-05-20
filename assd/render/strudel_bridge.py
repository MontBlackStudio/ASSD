from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path

from assd.config import settings
from assd.intent.schema import Intent
from assd.render.base import RenderPrerequisiteError, RenderResult
from assd.render.events import recipe_weights
from assd.render.postprocess import normalize_loudness
from assd.render.smoke import (
    SuperDirtSmokeError,
    _run_recording_session,
    controls_to_osc_args,
    send_dirt_bundle,
)

BRIDGE_DIR = settings.repo_root / "bridge"
BRIDGE_SCRIPT = BRIDGE_DIR / "strudel_eval.mjs"
SCHEDULE_LATENCY = 0.6  # seconds of headroom before the first scheduled event


class StrudelBridgeError(RuntimeError):
    pass


def run_strudel_eval(code: str, bpm: float, cycles: int) -> dict:
    """Evaluate real Strudel code headlessly and return its event timeline.

    The Node bridge (bridge/strudel_eval.mjs) uses @strudel/transpiler +
    @strudel/core, so mini-notation, slice, swing and euclid are evaluated by
    Strudel itself rather than re-derived from the Intent. This is the timeline
    that actually gets rendered, so audio matches the candidate code.
    """
    node = shutil.which("node")
    if not node:
        raise RenderPrerequisiteError("Strudel bridge needs Node.js on PATH (install Node 18+).")
    if not BRIDGE_SCRIPT.exists():
        raise RenderPrerequisiteError(f"Strudel bridge script missing: {BRIDGE_SCRIPT}")
    if not (BRIDGE_DIR / "node_modules" / "@strudel").exists():
        raise RenderPrerequisiteError(
            f"Strudel npm packages not installed. Run: (cd {BRIDGE_DIR} && npm install)"
        )
    proc = subprocess.run(
        [node, str(BRIDGE_SCRIPT), "--bpm", str(bpm), "--cycles", str(cycles)],
        input=code,
        capture_output=True,
        text=True,
        timeout=60,
        cwd=str(BRIDGE_DIR),
    )
    if proc.returncode != 0:
        raise StrudelBridgeError(f"Strudel evaluation failed:\n{proc.stderr.strip()}")
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise StrudelBridgeError(f"Strudel bridge returned invalid JSON: {exc}\n{proc.stdout[:500]}")


class StrudelBridgeRenderEngine:
    """Render a candidate by evaluating its real Strudel code, then recording it.

    Pipeline: Strudel code -> headless @strudel evaluation -> timed OSC bundles
    (timetag-scheduled, sample-accurate) -> SuperDirt -> recorded WAV.
    """

    name = "strudel"

    def doctor(self) -> dict:
        return {
            "node": shutil.which("node"),
            "sclang": shutil.which("sclang"),
            "scsynth": shutil.which("scsynth"),
            "strudel_packages": (BRIDGE_DIR / "node_modules" / "@strudel").exists(),
        }

    def assert_ready(self) -> None:
        info = self.doctor()
        missing = [name for name in ("node", "sclang", "scsynth") if not info.get(name)]
        if missing:
            raise RenderPrerequisiteError(
                "Strudel bridge renderer is not ready. Missing: " + ", ".join(missing)
            )
        if not info.get("strudel_packages"):
            raise RenderPrerequisiteError(
                f"Strudel npm packages not installed. Run: (cd {BRIDGE_DIR} && npm install)"
            )

    def render(self, intent: Intent, candidate_code: str, out: Path) -> RenderResult:
        self.assert_ready()
        cycles = max(1, int(intent.duration_bars))
        timeline = run_strudel_eval(candidate_code, bpm=intent.bpm, cycles=cycles)
        events = timeline["events"]
        if not events:
            raise RenderPrerequisiteError("Strudel evaluation produced zero events")

        cps = float(timeline["cps"])
        duration = cycles / cps
        manifest_path = out.with_suffix(".events.json")
        _write_manifest(manifest_path, intent, timeline)

        def playback(active_port: int) -> None:
            start = time.time() + SCHEDULE_LATENCY
            for event in events:
                args = controls_to_osc_args(
                    event["controls"],
                    cps=cps,
                    cycle=float(event["cycle"]),
                    delta=float(event["duration_seconds"]) * cps,
                )
                send_dirt_bundle(active_port, start + float(event["time_seconds"]), args)

        seconds = duration + SCHEDULE_LATENCY + 1.0
        try:
            result = _run_recording_session(out, seconds, port=57120, playback=playback)
        except SuperDirtSmokeError as exc:
            raise RenderPrerequisiteError(str(exc)) from exc

        normalization = normalize_loudness(result.wav_path)
        return RenderResult(
            wav_path=result.wav_path,
            engine=self.name,
            details={
                "adapter": "headless-strudel-bridge",
                "bpm": intent.bpm,
                "cycles": cycles,
                "cps": cps,
                "event_count": len(events),
                "event_manifest_path": str(manifest_path),
                "duration_seconds": result.duration_seconds,
                "jack_started": result.jack_started,
                "normalization": normalization,
            },
        )


def _write_manifest(path: Path, intent: Intent, timeline: dict) -> Path:
    from collections import Counter

    sample_counts = dict(
        sorted(Counter(e["controls"].get("s", "?") for e in timeline["events"]).items())
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "engine": "strudel",
                "bpm": timeline["bpm"],
                "cps": timeline["cps"],
                "cycles": timeline["cycles"],
                "duration_seconds": timeline["cycles"] / float(timeline["cps"]),
                "event_count": timeline["event_count"],
                "sample_counts": sample_counts,
                "recipes": recipe_weights(intent),
                "events": timeline["events"],
            },
            indent=2,
        )
    )
    return path
