"""Async processor Lambda triggered by EventBridge (Transcribe state change) or GET fallback."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any

import boto3
from botocore.exceptions import ClientError

from shared.agent import extract_recipe
from shared.aws_utils import recipe_id_from_job, to_dynamodb


def _mark_failed(table: Any, recipe_id: str, message: str) -> None:
    table.update_item(
        Key={"recipe_id": recipe_id},
        UpdateExpression="SET #s = :s, #e = :e, updated_at = :u",
        ExpressionAttributeNames={"#s": "status", "#e": "error"},
        ExpressionAttributeValues={
            ":s": "failed",
            ":e": message,
            ":u": datetime.now(timezone.utc).isoformat(),
        },
    )


def handler(
    event: dict[str, Any],
    context: Any = None,
    *,
    ddb_table: Any | None = None,
    s3_client: Any | None = None,
    transcribe_client: Any | None = None,
    agent: Any | None = None,
) -> dict[str, Any]:
    detail = event.get("detail") or {}
    job_name = str(detail.get("TranscriptionJobName") or "").strip()
    job_status = str(detail.get("TranscriptionJobStatus") or "").strip()
    if not job_name:
        return {"skipped": True, "reason": "missing_job_name"}

    try:
        recipe_id = recipe_id_from_job(job_name)
    except ValueError as exc:
        return {"skipped": True, "reason": str(exc)}

    table = ddb_table or boto3.resource("dynamodb").Table(os.environ["RECIPES_TABLE"])
    if job_status == "FAILED":
        reason = detail.get("FailureReason") or "Could not transcribe this audio clip. Please check clarity and format."
        _mark_failed(table, recipe_id, reason)
        return {"recipe_id": recipe_id, "status": "failed"}

    if job_status != "COMPLETED":
        return {"skipped": True, "reason": f"ignored_status_{job_status}"}

    # Conditional claim guarantees EventBridge + GET fallback never invoke Bedrock twice.
    try:
        table.update_item(
            Key={"recipe_id": recipe_id},
            UpdateExpression="SET #s = :structuring, updated_at = :u",
            ConditionExpression="#s = :transcribing",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={
                ":structuring": "structuring",
                ":transcribing": "transcribing",
                ":u": datetime.now(timezone.utc).isoformat(),
            },
        )
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
            return {"skipped": True, "reason": "already_processing_or_done", "recipe_id": recipe_id}
        raise

    s3 = s3_client or boto3.client("s3")
    bucket = os.environ["AUDIO_BUCKET"]
    transcript_key = f"transcripts/{recipe_id}.json"

    try:
        obj = s3.get_object(Bucket=bucket, Key=transcript_key)
        transcript_payload = json.loads(obj["Body"].read().decode("utf-8"))
        recipe = extract_recipe(transcript_payload, agent=agent)
    except ValueError as exc:
        _mark_failed(table, recipe_id, str(exc))
        return {"recipe_id": recipe_id, "status": "failed", "error": str(exc)}
    except Exception as exc:
        msg = f"Could not extract recipe right now ({type(exc).__name__}). Please try again."
        _mark_failed(table, recipe_id, msg)
        return {"recipe_id": recipe_id, "status": "failed", "error": msg}

    table.update_item(
        Key={"recipe_id": recipe_id},
        UpdateExpression="SET #s = :s, recipe = :r, updated_at = :u REMOVE #e",
        ExpressionAttributeNames={"#s": "status", "#e": "error"},
        ExpressionAttributeValues={
            ":s": "ready",
            ":r": to_dynamodb(recipe.model_dump()),
            ":u": datetime.now(timezone.utc).isoformat(),
        },
    )
    return {"recipe_id": recipe_id, "status": "ready"}
