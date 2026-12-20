"""POST /upload-url — generate a presigned S3 PUT URL for audio/video uploads."""

from __future__ import annotations

import os
import posixpath
import uuid
from typing import Any

import boto3

from shared.aws_utils import ALLOWED_MEDIA_FORMATS, json_response, parse_json_body

MAX_FILE_BYTES = 100 * 1024 * 1024  # 100 MB safety ceiling for hackathon clips.


def handler(
    event: dict[str, Any],
    context: Any = None,
    *,
    s3_client: Any | None = None,
) -> dict[str, Any]:
    try:
        body = parse_json_body(event)
    except ValueError:
        return json_response(400, {"error": "Invalid JSON request body."})

    filename = str(body.get("filename") or "recording.webm").strip()
    content_type = str(body.get("content_type") or "audio/webm").strip()
    size_bytes = body.get("size_bytes")

    ext = posixpath.splitext(filename)[1].lower() or ".webm"
    if ext not in ALLOWED_MEDIA_FORMATS:
        return json_response(
            400,
            {
                "error": (
                    f"Unsupported file type '{ext}'. "
                    f"Please upload one of: {', '.join(sorted(ALLOWED_MEDIA_FORMATS))}."
                )
            },
        )

    if size_bytes is not None:
        try:
            size_int = int(size_bytes)
        except (TypeError, ValueError):
            return json_response(400, {"error": "size_bytes must be a positive integer."})
        if size_int <= 0:
            return json_response(400, {"error": "Uploaded file appears to be empty."})
        if size_int > MAX_FILE_BYTES:
            return json_response(400, {"error": "File is too large (max 100 MB)."})

    bucket = os.environ["AUDIO_BUCKET"]
    recipe_id = str(uuid.uuid4())
    s3_key = f"uploads/{recipe_id}{ext}"

    s3 = s3_client or boto3.client("s3")
    upload_url = s3.generate_presigned_url(
        ClientMethod="put_object",
        Params={"Bucket": bucket, "Key": s3_key, "ContentType": content_type},
        ExpiresIn=900,
    )

    return json_response(
        200,
        {
            "recipe_id": recipe_id,
            "s3_key": s3_key,
            "upload_url": upload_url,
            "expires_in_seconds": 900,
        },
    )
