from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from assd.intent.schema import Intent


@dataclass(frozen=True)
class RenderResult:
    wav_path: Path
    engine: str
    details: dict


class RenderEngine(Protocol):
    name: str

    def render(self, intent: Intent, candidate_code: str, out: Path) -> RenderResult:
        ...


class RenderPrerequisiteError(RuntimeError):
    """Raised when a render engine is selected but local prerequisites are missing."""
