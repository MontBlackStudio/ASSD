from __future__ import annotations
from typing import Literal
from pydantic import BaseModel, Field, field_validator

class Mood(BaseModel):
    primary: list[str] = Field(default_factory=list)
    secondary: list[str] = Field(default_factory=list)
    avoid: list[str] = Field(default_factory=list)

class Drums(BaseModel):
    break_density: float = Field(ge=0, le=1)
    kick_weight: float = Field(ge=0, le=1)
    swing: float = Field(ge=0, le=1)
    humanization: float = Field(ge=0, le=1)
    preferred_sources: list[str] = Field(default_factory=list)
    avoid: list[str] = Field(default_factory=list)

class Bass(BaseModel):
    presence: float = Field(ge=0, le=1)
    sub_focus: float = Field(ge=0, le=1)
    movement: str
    texture: list[str] = Field(default_factory=list)

class Acid(BaseModel):
    presence: float = Field(ge=0, le=1)
    resonance: float = Field(ge=0, le=1)
    role: str
    avoid: list[str] = Field(default_factory=list)

class Pads(BaseModel):
    presence: float = Field(ge=0, le=1)
    texture: str
    brightness: float = Field(ge=0, le=1)

class SpectralTarget(BaseModel):
    brightness: float = Field(ge=0, le=1)
    low_mid: float = Field(ge=0, le=1)
    harshness: float = Field(ge=0, le=1)
    sub_energy: float = Field(ge=0, le=1)

class RenderSpec(BaseModel):
    variant_count: int = Field(default=3, ge=1, le=32)
    seed_strategy: Literal["controlled_perturbation", "fixed", "random"] = "controlled_perturbation"
    sample_rate: int = Field(default=48000, ge=8000, le=192000)
    bit_depth: int = Field(default=24)

class Intent(BaseModel):
    project: str = "Acid 024"
    universe: str = "Sector 212"
    title_hint: str
    bpm: int = Field(ge=60, le=220)
    duration_bars: int = Field(default=8, ge=1, le=64)
    family: list[str]
    mood: Mood
    drums: Drums
    bass: Bass
    acid: Acid
    pads: Pads
    spectral_target: SpectralTarget
    forbidden: list[str] = Field(default_factory=list)
    render: RenderSpec = Field(default_factory=RenderSpec)

    @field_validator("family")
    @classmethod
    def family_not_empty(cls, value: list[str]) -> list[str]:
        if not value:
            raise ValueError("family must contain at least one tag")
        return value
