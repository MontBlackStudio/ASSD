from __future__ import annotations

from pathlib import Path

from assd.intent.schema import Intent
from assd.render.base import RenderResult
from assd.render.placeholder import render_placeholder


class PlaceholderRenderEngine:
    name = "placeholder"

    def render(self, intent: Intent, candidate_code: str, out: Path) -> RenderResult:
        wav = render_placeholder(intent, candidate_code, out)
        return RenderResult(
            wav_path=wav,
            engine=self.name,
            details={
                "warning": "Synthetic deterministic placeholder render. Not Strudel/SuperDirt audio.",
                "purpose": "Keeps ASSD library/analyze/rating loop testable while real renderer is unavailable.",
            },
        )
