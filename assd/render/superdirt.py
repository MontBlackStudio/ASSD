from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from assd.intent.schema import Intent
from assd.render.base import RenderPrerequisiteError, RenderResult


class SuperDirtRenderEngine:
    """Boundary for the future real Strudel/SuperDirt renderer.

    This class intentionally does not fake success. It verifies local SuperCollider
    prerequisites and fails loudly with actionable install commands when they are
    missing. The actual Strudel->OSC/SuperDirt bridge is the next spike.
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
        raise NotImplementedError(
            "SuperCollider is present, but the Strudel->SuperDirt bridge is not implemented yet. "
            "Next implementation target: evaluate Strudel headlessly and send OSC to SuperDirt while recording scsynth output."
        )
