"""Pydantic schema for structured Hinglish recipes extracted by the Strands agent."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

CONFIDENCE_CONFIRM_THRESHOLD = 0.6


class EstimatedAmount(BaseModel):
    low: float = Field(ge=0, description="Lower bound of the estimated quantity.")
    high: float = Field(ge=0, description="Upper bound of the estimated quantity.")
    unit: str = Field(min_length=1, description="Metric or kitchen unit (g, ml, tbsp, tsp, cup, piece).")

    @model_validator(mode="after")
    def check_range(self) -> EstimatedAmount:
        if self.high < self.low:
            raise ValueError("estimated_amount.high must be >= estimated_amount.low")
        return self


class Ingredient(BaseModel):
    name: str = Field(min_length=1)
    spoken_phrase: str = Field(min_length=1, description="Exact phrase the elder spoke.")
    estimated_amount: EstimatedAmount
    confidence: float = Field(ge=0.0, le=1.0)
    needs_confirmation: bool = False
    audio_start_ms: int = Field(ge=0)
    audio_end_ms: int = Field(ge=0)

    @model_validator(mode="after")
    def enforce_confirmation_and_time(self) -> Ingredient:
        if self.audio_end_ms < self.audio_start_ms:
            raise ValueError("audio_end_ms must be >= audio_start_ms")
        # Never allow low-confidence estimates to pass silently without confirmation.
        if self.confidence < CONFIDENCE_CONFIRM_THRESHOLD:
            self.needs_confirmation = True
        return self


class Cue(BaseModel):
    type: Literal["look", "smell", "sound", "touch"]
    text: str = Field(min_length=1)


class Step(BaseModel):
    order: int = Field(ge=1)
    instruction_en: str = Field(min_length=1)
    instruction_hinglish: str = Field(min_length=1)
    cues: list[Cue] = Field(default_factory=list)
    timer_seconds: int | None = Field(default=None, ge=1)
    audio_start_ms: int = Field(ge=0)
    audio_end_ms: int = Field(ge=0)

    @model_validator(mode="after")
    def check_time(self) -> Step:
        if self.audio_end_ms < self.audio_start_ms:
            raise ValueError("audio_end_ms must be >= audio_start_ms")
        return self


class Recipe(BaseModel):
    title: str = Field(min_length=1)
    servings_guess: str = Field(min_length=1)
    ingredients: list[Ingredient] = Field(min_length=1)
    steps: list[Step] = Field(min_length=1)
    ask_dadi_message: str = Field(min_length=1)

    @model_validator(mode="after")
    def sort_steps(self) -> Recipe:
        self.steps = sorted(self.steps, key=lambda s: s.order)
        return self
