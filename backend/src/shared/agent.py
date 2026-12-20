"""Strands Agents recipe extractor backed by Amazon Bedrock."""

from __future__ import annotations

import os
import re
from typing import Any

from pydantic import ValidationError
from strands import Agent, tool
from strands.models import BedrockModel

from shared.schema import CONFIDENCE_CONFIRM_THRESHOLD, Recipe
from shared.transcribe_parser import format_transcript_with_timestamps

SYSTEM_PROMPT = (
    "You turn an elder's Hinglish cooking commentary into a precise, beginner-friendly recipe. "
    "Never invent quantities silently. If a measure is vague, estimate a range and lower the confidence. "
    "Always call estimate_vague_quantity for imprecise Hinglish measures (like 'thoda sa', 'ek mutthi', "
    "'andaaz se', 'chutki bhar', 'katori', 'glass'). "
    "Anchor every ingredient and step to exact audio_start_ms and audio_end_ms from the timestamped transcript. "
    "Extract sensory cues (look, smell, sound, touch) per step as practical 'Look for this' tips for a beginner. "
    "Set timer_seconds whenever a duration is mentioned. "
    "Write ask_dadi_message as a warm, ready-to-send WhatsApp message in Hinglish with 3-5 short questions "
    "about every ingredient where needs_confirmation is true."
)

# Typical North Indian home-kitchen ranges for vague Hinglish quantities.
_VAGUE_ESTIMATES: list[tuple[re.Pattern[str], float, float, str, float]] = [
    (re.compile(r"chutki\s*bhar|pinch"), 0.25, 0.5, "tsp", 0.55),
    (re.compile(r"ek\s*mutthi|mutthi\s*bhar|handful"), 25.0, 40.0, "g", 0.52),
    (re.compile(r"thoda\s*sa|thodi\s*si|halka\s*sa|zara\s*sa"), 1.0, 2.0, "tbsp", 0.45),
    (re.compile(r"andaaz\s*se|hisaab\s*se|swaad\s*anusaar|to\s*taste"), 1.0, 2.0, "tbsp", 0.35),
    (re.compile(r"katori"), 150.0, 200.0, "ml", 0.65),
    (re.compile(r"glass"), 250.0, 300.0, "ml", 0.72),
    (re.compile(r"bada\s*chammach"), 14.0, 16.0, "ml", 0.8),
    (re.compile(r"chhota\s*chammach"), 4.0, 6.0, "ml", 0.8),
]


@tool
def estimate_vague_quantity(phrase: str, ingredient: str, context: str = "") -> dict[str, Any]:
    """Estimate a practical range for vague Hinglish cooking quantities.

    Args:
        phrase: The spoken quantity phrase, e.g. 'thoda sa ghee' or 'andaaz se cheeni'.
        ingredient: The ingredient name being measured, e.g. 'sugar', 'ghee', 'cardamom'.
        context: Optional batch context such as 'for 1 kg carrots'.
    """
    text = phrase.lower()
    ing = ingredient.lower()

    # Ingredient-specific refinements for common winter recipes.
    if "ghee" in ing and re.search(r"thoda|thodi|andaaz", text):
        low, high, unit, conf = 2.0, 4.0, "tbsp", 0.45
    elif re.search(r"cheeni|sugar|gud|jaggery", ing) and re.search(r"andaaz|hisaab|thodi|swaad", text):
        low, high, unit, conf = 80.0, 150.0, "g", 0.35
    elif re.search(r"namak|salt", ing) and re.search(r"andaaz|swaad|thoda", text):
        low, high, unit, conf = 0.5, 1.5, "tsp", 0.4
    else:
        low, high, unit, conf = 1.0, 2.0, "tbsp", 0.38
        for pattern, p_low, p_high, p_unit, p_conf in _VAGUE_ESTIMATES:
            if pattern.search(text):
                low, high, unit, conf = p_low, p_high, p_unit, p_conf
                break

    note = f"Estimated from '{phrase}' for {ingredient}"
    if context:
        note += f" ({context})"

    return {
        "estimated_amount": {"low": low, "high": high, "unit": unit},
        "confidence": conf,
        "needs_confirmation": conf < CONFIDENCE_CONFIRM_THRESHOLD,
        "note": note,
    }


def build_agent(
    model_id: str | None = None,
    region_name: str | None = None,
) -> Agent:
    resolved_model_id = model_id or os.environ.get(
        "BEDROCK_MODEL_ID", "apac.anthropic.claude-3-5-sonnet-20241022-v2:0"
    )
    resolved_region = (
        region_name
        or os.environ.get("BEDROCK_REGION")
        or os.environ.get("AWS_REGION", "ap-south-1")
    )
    model = BedrockModel(model_id=resolved_model_id, region_name=resolved_region)
    return Agent(
        model=model,
        tools=[estimate_vague_quantity],
        system_prompt=SYSTEM_PROMPT,
        structured_output_model=Recipe,
        callback_handler=None,
    )


def _coerce_recipe(raw_result: Any) -> Recipe:
    structured = getattr(raw_result, "structured_output", raw_result)
    if isinstance(structured, Recipe):
        return structured
    if isinstance(structured, dict):
        return Recipe.model_validate(structured)
    if isinstance(structured, str):
        return Recipe.model_validate_json(structured)
    raise ValueError(f"Agent returned unexpected output type: {type(structured).__name__}")


def extract_recipe(
    transcribe_payload: dict[str, Any],
    agent: Any | None = None,
) -> Recipe:
    """Run the Strands agent on an Amazon Transcribe JSON payload, retrying once on schema failure."""
    formatted_transcript = format_transcript_with_timestamps(transcribe_payload)
    runner = agent if agent is not None else build_agent()

    base_prompt = (
        "Here is the elder's Hinglish cooking transcript with millisecond timestamps:\n\n"
        f"{formatted_transcript}\n\n"
        "Extract the complete structured Recipe. Keep audio_start_ms/audio_end_ms grounded to these timestamps."
    )

    last_error: Exception | None = None
    for attempt in range(2):
        prompt = (
            base_prompt
            if attempt == 0
            else (
                f"{base_prompt}\n\n"
                f"Your previous output failed schema validation:\n{last_error}\n"
                "Please fix the issue and return a valid Recipe object."
            )
        )
        try:
            response = runner(prompt)
            return _coerce_recipe(response)
        except (ValidationError, ValueError) as exc:
            last_error = exc
            if attempt == 1:
                raise ValueError(f"Recipe extraction failed schema validation after retry: {exc}") from exc

    raise RuntimeError("Unreachable retry state")
