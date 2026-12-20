"""Shared helpers for API Gateway responses, DynamoDB Decimal conversion, and job naming."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

CORS_HEADERS = {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
}

ALLOWED_MEDIA_FORMATS: dict[str, str] = {
    ".mp3": "mp3",
    ".mp4": "mp4",
    ".m4a": "mp4",
    ".wav": "wav",
    ".flac": "flac",
    ".ogg": "ogg",
    ".amr": "amr",
    ".webm": "webm",
    ".mov": "mp4",
}

JOB_PREFIX = "dadi-"


def json_response(status_code: int, body: dict[str, Any]) -> dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": CORS_HEADERS,
        "body": json.dumps(body, default=_json_default),
    }


def parse_json_body(event: dict[str, Any]) -> dict[str, Any]:
    raw = event.get("body")
    if not raw:
        return {}
    if isinstance(raw, dict):
        return raw
    return json.loads(raw)


def to_dynamodb(value: Any) -> Any:
    """Recursively convert floats to Decimal for boto3 DynamoDB writes."""
    if isinstance(value, bool):
        return value
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, dict):
        return {k: to_dynamodb(v) for k, v in value.items()}
    if isinstance(value, list):
        return [to_dynamodb(v) for v in value]
    return value


def from_dynamodb(value: Any) -> Any:
    """Recursively convert Decimal back to int/float for JSON responses."""
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    if isinstance(value, dict):
        return {k: from_dynamodb(v) for k, v in value.items()}
    if isinstance(value, list):
        return [from_dynamodb(v) for v in value]
    return value


def job_name_for(recipe_id: str) -> str:
    return f"{JOB_PREFIX}{recipe_id}"


def recipe_id_from_job(job_name: str) -> str:
    if not job_name.startswith(JOB_PREFIX):
        raise ValueError(f"Unrecognized transcription job name: {job_name}")
    return job_name[len(JOB_PREFIX) :]


def _json_default(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return int(obj) if obj % 1 == 0 else float(obj)
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")
