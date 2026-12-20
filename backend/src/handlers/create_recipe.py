"""POST /recipes — save initial recipe record and start Amazon Transcribe (hi-IN)."""

from __future__ import annotations

import os
import posixpath
from datetime import datetime, timezone
from typing import Any

import boto3
from botocore.exceptions import ClientError

from shared.aws_utils import ALLOWED_MEDIA_FORMATS, job_name_for, json_response, parse_json_body


def handler(
    event: dict[str, Any],
    context: Any = None,
    *,
    ddb_table: Any | None = None,
    transcribe_client: Any | None = None,
) -> dict[str, Any]:
    try:
        body = parse_json_body(event)
    except ValueError:
        return json_response(400, {"error": "Invalid JSON request body."})

    recipe_id = str(body.get("recipe_id") or "").strip()
    s3_key = str(body.get("s3_key") or "").strip()
    if not recipe_id or not s3_key or not s3_key.startswith("uploads/"):
        return json_response(400, {"error": "Valid recipe_id and uploads/ s3_key are required."})

    ext = posixpath.splitext(s3_key)[1].lower()
    media_format = ALLOWED_MEDIA_FORMATS.get(ext)
    if not media_format:
        return json_response(400, {"error": f"Unsupported audio format '{ext}'."})

    bucket = os.environ["AUDIO_BUCKET"]
    table = ddb_table or boto3.resource("dynamodb").Table(os.environ["RECIPES_TABLE"])
    transcribe = transcribe_client or boto3.client("transcribe")

    job_name = job_name_for(recipe_id)
    transcript_key = f"transcripts/{recipe_id}.json"
    now = datetime.now(timezone.utc).isoformat()

    item = {
        "recipe_id": recipe_id,
        "status": "transcribing",
        "s3_key": s3_key,
        "transcript_key": transcript_key,
        "transcribe_job_name": job_name,
        "created_at": now,
        "updated_at": now,
    }
    table.put_item(Item=item)

    try:
        transcribe.start_transcription_job(
            TranscriptionJobName=job_name,
            LanguageCode="hi-IN",
            MediaFormat=media_format,
            Media={"MediaFileUri": f"s3://{bucket}/{s3_key}"},
            OutputBucketName=bucket,
            OutputKey=transcript_key,
        )
    except ClientError as exc:
        msg = exc.response.get("Error", {}).get("Message", "Failed to start transcription job.")
        table.update_item(
            Key={"recipe_id": recipe_id},
            UpdateExpression="SET #s = :s, #e = :e, updated_at = :u",
            ExpressionAttributeNames={"#s": "status", "#e": "error"},
            ExpressionAttributeValues={
                ":s": "failed",
                ":e": f"Could not start audio transcription: {msg}",
                ":u": datetime.now(timezone.utc).isoformat(),
            },
        )
        return json_response(502, {"error": f"Could not start transcription: {msg}"})

    return json_response(
        202,
        {
            "id": recipe_id,
            "recipe_id": recipe_id,
            "status": "transcribing",
        },
    )
