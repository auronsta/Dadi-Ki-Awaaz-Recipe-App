"""GET /recipes/{id} — return status, presigned audio URL, and structured recipe when ready.

Fallback: if status is still `transcribing` and the Transcribe job is already COMPLETED,
asynchronously invokes the processor Lambda so the UI never hangs on missed EventBridge events.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any

import boto3
from botocore.exceptions import ClientError

from shared.aws_utils import from_dynamodb, json_response


def handler(
    event: dict[str, Any],
    context: Any = None,
    *,
    ddb_table: Any | None = None,
    s3_client: Any | None = None,
    transcribe_client: Any | None = None,
    lambda_client: Any | None = None,
) -> dict[str, Any]:
    recipe_id = ((event.get("pathParameters") or {}).get("id") or "").strip()
    if not recipe_id:
        return json_response(400, {"error": "Recipe ID is required."})

    table = ddb_table or boto3.resource("dynamodb").Table(os.environ["RECIPES_TABLE"])
    res = table.get_item(Key={"recipe_id": recipe_id})
    raw_item = res.get("Item")
    if not raw_item:
        return json_response(404, {"error": "Recipe not found."})

    item = from_dynamodb(raw_item)
    status = item.get("status", "transcribing")
    s3 = s3_client or boto3.client("s3")
    bucket = os.environ["AUDIO_BUCKET"]

    # Fallback trigger when EventBridge hasn't fired yet or was delayed.
    if status == "transcribing" and item.get("transcribe_job_name"):
        transcribe = transcribe_client or boto3.client("transcribe")
        try:
            job_res = transcribe.get_transcription_job(
                TranscriptionJobName=item["transcribe_job_name"]
            )
            job = job_res.get("TranscriptionJob", {})
            job_status = job.get("TranscriptionJobStatus")
            if job_status == "COMPLETED":
                lam = lambda_client or boto3.client("lambda")
                lam.invoke(
                    FunctionName=os.environ["PROCESSOR_FUNCTION_NAME"],
                    InvocationType="Event",
                    Payload=json.dumps(
                        {
                            "source": "fallback.get_recipe",
                            "detail": {
                                "TranscriptionJobName": item["transcribe_job_name"],
                                "TranscriptionJobStatus": "COMPLETED",
                            },
                        }
                    ).encode("utf-8"),
                )
                status = "structuring"
            elif job_status == "FAILED":
                reason = job.get("FailureReason") or "Transcription failed — please try a clearer audio clip."
                table.update_item(
                    Key={"recipe_id": recipe_id},
                    UpdateExpression="SET #s = :s, #e = :e, updated_at = :u",
                    ExpressionAttributeNames={"#s": "status", "#e": "error"},
                    ExpressionAttributeValues={
                        ":s": "failed",
                        ":e": reason,
                        ":u": datetime.now(timezone.utc).isoformat(),
                    },
                )
                status = "failed"
                item["error"] = reason
        except ClientError:
            # Keep returning current DynamoDB status on transient Transcribe poll issues.
            pass

    audio_url = None
    if item.get("s3_key"):
        audio_url = s3.generate_presigned_url(
            ClientMethod="get_object",
            Params={"Bucket": bucket, "Key": item["s3_key"]},
            ExpiresIn=3600,
        )

    payload: dict[str, Any] = {
        "id": recipe_id,
        "status": status,
        "audio_url": audio_url,
        "updated_at": item.get("updated_at"),
    }
    if status == "ready" and item.get("recipe"):
        payload["recipe"] = item["recipe"]
    if status == "failed":
        payload["error"] = item.get("error") or "Recipe processing failed."

    return json_response(200, payload)
