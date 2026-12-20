"""Convert Amazon Transcribe word-timestamp JSON into compact prompt lines."""

from __future__ import annotations

from typing import Any


def format_transcript_with_timestamps(payload: dict[str, Any], max_words_per_line: int = 16) -> str:
    """Return `[startms-endms] text` lines from an Amazon Transcribe JSON document.

    Raises ValueError if the transcript is missing or empty.
    """
    results = payload.get("results") or {}
    items = results.get("items") or []

    chunks: list[dict[str, Any]] = []
    cur_words: list[str] = []
    cur_start: int | None = None
    cur_end: int | None = None

    def flush() -> None:
        nonlocal cur_words, cur_start, cur_end
        if cur_words and cur_start is not None and cur_end is not None:
            chunks.append({"start_ms": cur_start, "end_ms": cur_end, "text": " ".join(cur_words)})
        cur_words = []
        cur_start = None
        cur_end = None

    for item in items:
        item_type = item.get("type")
        alts = item.get("alternatives") or []
        content = (alts[0].get("content") or "").strip() if alts else ""
        if not content:
            continue

        if item_type == "punctuation":
            if cur_words:
                cur_words[-1] = f"{cur_words[-1]}{content}"
            if content in {".", "?", "!", "।"}:
                flush()
            continue

        if item_type != "pronunciation":
            continue

        try:
            start_ms = round(float(item["start_time"]) * 1000)
            end_ms = round(float(item["end_time"]) * 1000)
        except (KeyError, TypeError, ValueError):
            continue

        if cur_start is None:
            cur_start = start_ms
        cur_end = max(end_ms, start_ms)
        cur_words.append(content)

        if len(cur_words) >= max_words_per_line:
            flush()

    flush()

    if chunks:
        return "\n".join(f"[{c['start_ms']}ms-{c['end_ms']}ms] {c['text']}" for c in chunks)

    # Fallback if Transcribe returned plain text without word items.
    transcripts = results.get("transcripts") or []
    raw_text = " ".join((t.get("transcript") or "").strip() for t in transcripts).strip()
    if not raw_text:
        raise ValueError("Transcript is empty — please upload a clearer recording with spoken instructions.")
    return f"[0ms-0ms] {raw_text}"
