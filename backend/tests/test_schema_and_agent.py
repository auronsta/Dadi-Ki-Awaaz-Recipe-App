"""Unit tests for Pydantic schema, Transcribe parser, and Strands agent logic."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from shared.agent import estimate_vague_quantity, extract_recipe
from shared.schema import Ingredient, Recipe
from shared.transcribe_parser import format_transcript_with_timestamps

SAMPLES_DIR = Path(__file__).resolve().parents[2] / "samples"


def test_sample_recipe_matches_schema() -> None:
    raw = json.loads((SAMPLES_DIR / "gajar-ka-halwa-recipe.json").read_text())
    recipe = Recipe.model_validate(raw)
    assert recipe.title == "Dadi's Gajar ka Halwa"
    assert any(i.needs_confirmation for i in recipe.ingredients)
    assert all(i.needs_confirmation for i in recipe.ingredients if i.confidence < 0.6)
    assert all(s.audio_end_ms >= s.audio_start_ms for s in recipe.steps)


def test_ingredient_enforces_needs_confirmation_below_threshold() -> None:
    ing = Ingredient(
        name="Sugar",
        spoken_phrase="andaaz se cheeni",
        estimated_amount={"low": 80, "high": 150, "unit": "g"},
        confidence=0.4,
        needs_confirmation=False,  # Should be flipped to True by validator.
        audio_start_ms=1000,
        audio_end_ms=3000,
    )
    assert ing.needs_confirmation is True


def test_estimate_vague_quantity_tool() -> None:
    ghee = estimate_vague_quantity("thoda sa desi ghee", "desi ghee")
    assert ghee["estimated_amount"]["unit"] == "tbsp"
    assert ghee["confidence"] < 0.6
    assert ghee["needs_confirmation"] is True

    sugar = estimate_vague_quantity("andaaz se cheeni", "sugar", "for 1 kg carrots")
    assert sugar["estimated_amount"]["low"] == 80.0
    assert sugar["estimated_amount"]["high"] == 150.0
    assert sugar["needs_confirmation"] is True

    nuts = estimate_vague_quantity("ek mutthi", "kaju")
    assert nuts["estimated_amount"]["unit"] == "g"


def test_format_transcript_with_sample_and_empty_error() -> None:
    sample_tx = json.loads((SAMPLES_DIR / "gajar-ka-halwa-transcript.json").read_text())
    formatted = format_transcript_with_timestamps(sample_tx)
    assert "ms-" in formatted
    assert "thoda sa desi ghee" in formatted

    with pytest.raises(ValueError, match="empty"):
        format_transcript_with_timestamps({"results": {"transcripts": [{"transcript": ""}], "items": []}})


def test_extract_recipe_retries_once_on_schema_failure() -> None:
    sample_tx = json.loads((SAMPLES_DIR / "gajar-ka-halwa-transcript.json").read_text())
    valid_recipe = json.loads((SAMPLES_DIR / "gajar-ka-halwa-recipe.json").read_text())

    calls: list[str] = []

    def fake_agent(prompt: str):
        calls.append(prompt)
        if len(calls) == 1:
            return SimpleNamespace(structured_output={"title": "broken"})
        return SimpleNamespace(structured_output=valid_recipe)

    recipe = extract_recipe(sample_tx, agent=fake_agent)
    assert len(calls) == 2
    assert "failed schema validation" in calls[1]
    assert recipe.title == "Dadi's Gajar ka Halwa"


def test_extract_recipe_fails_after_second_invalid_output() -> None:
    sample_tx = json.loads((SAMPLES_DIR / "gajar-ka-halwa-transcript.json").read_text())

    def always_bad(_prompt: str):
        return SimpleNamespace(structured_output={"bad": True})

    with pytest.raises(ValueError, match="after retry"):
        extract_recipe(sample_tx, agent=always_bad)
