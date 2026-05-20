from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from assd.intent.schema import Intent
from assd.render.base import RenderPrerequisiteError, RenderResult
from assd.render.events import build_superdirt_events, write_event_manifest
from assd.render.postprocess import normalize_loudness
from assd.render.smoke import SuperDirtSmokeError, run_superdirt_render


class SuperDirtRenderEngine:
    """Real-but-constrained SuperDirt renderer for ASSD candidates.

    This is not a full Strudel evaluator yet. It compiles the current Intent plus
    candidate seed into a deterministic SuperDirt event timeline, then uses the
    proven headless SuperCollider recording path.
    """

    name = "superdirt"

    def doctor(self) -> dict:
        return {
            "sclang": shutil.which("sclang"),
            "scsynth": shutil.which("scsynth"),
            "node": shutil.which("node"),
            "npm": shutil.which("npm"),
            "pipewire": shutil.which("pipewire"),
        }

    def assert_ready(self) -> None:
        info = self.doctor()
        missing = [name for name in ("sclang", "scsynth") if not info.get(name)]
        if missing:
            raise RenderPrerequisiteError(
                "SuperDirt renderer is not ready. Missing: "
                + ", ".join(missing)
                + ". On Ubuntu run: sudo apt install supercollider supercollider-server supercollider-language. "
                + "Then install SuperDirt from sclang: Quarks.install(\"SuperDirt\"); thisProcess.recompile."
            )

    def version_report(self) -> dict:
        info = self.doctor()
        report = dict(info)
        for cmd in ("sclang", "scsynth"):
            exe = info.get(cmd)
            if exe:
                try:
                    proc = subprocess.run([exe, "-v"], capture_output=True, text=True, timeout=10)
                    report[f"{cmd}_version"] = (proc.stdout or proc.stderr).strip()
                except Exception as exc:  # pragma: no cover - machine specific
                    report[f"{cmd}_version_error"] = str(exc)
        return report

    def render(self, intent: Intent, candidate_code: str, out: Path) -> RenderResult:
        self.assert_ready()
        variant_index = _variant_index_from_path(out)
        events = build_superdirt_events(intent, candidate_code, variant_index=variant_index)
        manifest_path = out.with_suffix(".events.json")
        write_event_manifest(manifest_path, intent, events, variant_index)
        seconds = _duration_seconds(intent) + 1.0
        try:
            result = run_superdirt_render(out, events=events, seconds=seconds, bpm=intent.bpm)
        except SuperDirtSmokeError as exc:
            raise RenderPrerequisiteError(str(exc)) from exc
        normalization = normalize_loudness(result.wav_path)
        return RenderResult(
            wav_path=result.wav_path,
            engine=self.name,
            details={
                "adapter": "constrained-superdirt-events",
                "warning": "Not full Strudel runtime yet; deterministic Intent/Candidate -> SuperDirt event adapter.",
                "variant_index": variant_index,
                "event_count": len(events),
                "event_manifest_path": str(manifest_path),
                "duration_seconds": result.duration_seconds,
                "jack_started": result.jack_started,
                "normalization": normalization,
            },
        )


def _variant_index_from_path(out: Path) -> int:
    match = re.search(r"candidate_(\d+)", out.stem)
    return int(match.group(1)) if match else 1


def _duration_seconds(intent: Intent) -> float:
    return (60.0 / intent.bpm) * 4.0 * intent.duration_bars
