"""Unit tests for Lambda handlers using lightweight in-memory AWS fakes."""

from __future__ import annotations

import io
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import yaml
from botocore.exceptions import ClientError

from handlers import create_recipe, get_recipe, process_recipe, upload_url
from shared.aws_utils import from_dynamodb, job_name_for

SAMPLES_DIR = Path(__file__).resolve().parents[2] / "samples"
TEMPLATE_PATH = Path(__file__).resolve().parents[1] / "template.yaml"


class FakeTable:
    def __init__(self) -> None:
        self.items: dict[str, dict[str, Any]] = {}

    def put_item(self, Item: dict[str, Any]) -> None:
        self.items[Item["recipe_id"]] = dict(Item)

    def get_item(self, Key: dict[str, Any]) -> dict[str, Any]:
        item = self.items.get(Key["recipe_id"])
        return {"Item": dict(item)} if item else {}

    def update_item(
        self,
        Key: dict[str, Any],
        UpdateExpression: str,
        ExpressionAttributeNames: dict[str, str],
        ExpressionAttributeValues: dict[str, Any],
        ConditionExpression: str | None = None,
    ) -> None:
        item = self.items[Key["recipe_id"]]
        if ConditionExpression == "#s = :transcribing" and item.get("status") != ExpressionAttributeValues[":transcribing"]:
            raise ClientError(
                {"Error": {"Code": "ConditionalCheckFailedException", "Message": "already updated"}},
                "UpdateItem",
            )
        if ":structuring" in ExpressionAttributeValues:
            item["status"] = ExpressionAttributeValues[":structuring"]
        elif ":s" in ExpressionAttributeValues:
            item["status"] = ExpressionAttributeValues[":s"]
        if ":r" in ExpressionAttributeValues:
            item["recipe"] = ExpressionAttributeValues[":r"]
        if ":e" in ExpressionAttributeValues:
            item["error"] = ExpressionAttributeValues[":e"]
        if "REMOVE #e" in UpdateExpression:
            item.pop("error", None)
        if ":u" in ExpressionAttributeValues:
            item["updated_at"] = ExpressionAttributeValues[":u"]


class FakeS3:
    def __init__(self, objects: dict[str, bytes] | None = None) -> None:
        self.objects = objects or {}

    def generate_presigned_url(self, ClientMethod: str, Params: dict[str, Any], ExpiresIn: int) -> str:
        return f"https://example-s3.test/{ClientMethod}/{Params['Key']}?exp={ExpiresIn}"

    def get_object(self, Bucket: str, Key: str) -> dict[str, Any]:
        return {"Body": io.BytesIO(self.objects[Key])}


class FakeTranscribe:
    def __init__(self, status: str = "IN_PROGRESS", failure_reason: str = "") -> None:
        self.started: list[dict[str, Any]] = []
        self.status = status
        self.failure_reason = failure_reason

    def start_transcription_job(self, **kwargs: Any) -> dict[str, Any]:
        self.started.append(kwargs)
        return {"TranscriptionJob": {"TranscriptionJobStatus": "IN_PROGRESS"}}

    def get_transcription_job(self, TranscriptionJobName: str) -> dict[str, Any]:
        return {
            "TranscriptionJob": {
                "TranscriptionJobName": TranscriptionJobName,
                "TranscriptionJobStatus": self.status,
                "FailureReason": self.failure_reason,
            }
        }


class FakeLambda:
    def __init__(self) -> None:
        self.invocations: list[dict[str, Any]] = []

    def invoke(self, **kwargs: Any) -> dict[str, Any]:
        self.invocations.append(kwargs)
        return {"StatusCode": 202}


@pytest.fixture(autouse=True)
def aws_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUDIO_BUCKET", "test-dadi-bucket")
    monkeypatch.setenv("RECIPES_TABLE", "test-dadi-recipes")
    monkeypatch.setenv("PROCESSOR_FUNCTION_NAME", "dadi-processor")
    monkeypatch.setenv("BEDROCK_MODEL_ID", "test-model")
    monkeypatch.setenv("BEDROCK_REGION", "ap-south-1")


def test_end_to_end_pipeline_handlers() -> None:
    table = FakeTable()
    sample_tx_bytes = (SAMPLES_DIR / "gajar-ka-halwa-transcript.json").read_bytes()
    sample_recipe = json.loads((SAMPLES_DIR / "gajar-ka-halwa-recipe.json").read_text())
    transcribe = FakeTranscribe(status="COMPLETED")
    lam = FakeLambda()

    # 1. Presigned upload URL.
    up_res = upload_url.handler(
        {"body": json.dumps({"filename": "dadi.m4a", "content_type": "audio/mp4", "size_bytes": 1024})},
        s3_client=FakeS3(),
    )
    assert up_res["statusCode"] == 200
    up_body = json.loads(up_res["body"])
    recipe_id = up_body["recipe_id"]
    s3_key = up_body["s3_key"]

    # Reject unsupported file extension.
    bad_up = upload_url.handler({"body": json.dumps({"filename": "notes.pdf"})}, s3_client=FakeS3())
    assert bad_up["statusCode"] == 400

    # 2. Start Transcribe job.
    cr_res = create_recipe.handler(
        {"body": json.dumps({"recipe_id": recipe_id, "s3_key": s3_key})},
        ddb_table=table,
        transcribe_client=transcribe,
    )
    assert cr_res["statusCode"] == 202
    assert transcribe.started[0]["LanguageCode"] == "hi-IN"

    # 3. GET fallback triggers processor asynchronously when job COMPLETED.
    s3 = FakeS3({f"transcripts/{recipe_id}.json": sample_tx_bytes})
    poll_res = get_recipe.handler(
        {"pathParameters": {"id": recipe_id}},
        ddb_table=table,
        s3_client=s3,
        transcribe_client=transcribe,
        lambda_client=lam,
    )
    assert poll_res["statusCode"] == 200
    assert json.loads(poll_res["body"])["status"] == "structuring"
    assert len(lam.invocations) == 1
    assert lam.invocations[0]["InvocationType"] == "Event"

    # 4. Processor runs Strands agent and writes ready recipe (Decimals converted cleanly).
    proc_res = process_recipe.handler(
        {
            "detail": {
                "TranscriptionJobName": job_name_for(recipe_id),
                "TranscriptionJobStatus": "COMPLETED",
            }
        },
        ddb_table=table,
        s3_client=s3,
        agent=lambda _prompt: SimpleNamespace(structured_output=sample_recipe),
    )
    assert proc_res["status"] == "ready"

    # Duplicate EventBridge delivery must be skipped idempotently.
    dup_res = process_recipe.handler(
        {
            "detail": {
                "TranscriptionJobName": job_name_for(recipe_id),
                "TranscriptionJobStatus": "COMPLETED",
            }
        },
        ddb_table=table,
        s3_client=s3,
        agent=lambda _prompt: pytest.fail("Should not re-run agent"),
    )
    assert dup_res["skipped"] is True

    # 5. GET returns ready recipe with float values restored.
    final_res = get_recipe.handler(
        {"pathParameters": {"id": recipe_id}},
        ddb_table=table,
        s3_client=s3,
        transcribe_client=transcribe,
        lambda_client=lam,
    )
    final_body = json.loads(final_res["body"])
    assert final_body["status"] == "ready"
    assert final_body["recipe"]["title"] == "Dadi's Gajar ka Halwa"
    assert isinstance(from_dynamodb(table.items[recipe_id]["recipe"])["ingredients"][0]["confidence"], float)
    assert final_body["audio_url"].startswith("https://example-s3.test/get_object/")


def test_processor_handles_transcribe_failure() -> None:
    table = FakeTable()
    rid = "abc-123"
    table.put_item({"recipe_id": rid, "status": "transcribing"})

    res = process_recipe.handler(
        {
            "detail": {
                "TranscriptionJobName": job_name_for(rid),
                "TranscriptionJobStatus": "FAILED",
                "FailureReason": "Audio stream could not be decoded.",
            }
        },
        ddb_table=table,
    )
    assert res["status"] == "failed"
    assert table.items[rid]["error"] == "Audio stream could not be decoded."


def test_sam_template_parses_with_required_resources() -> None:
    class CfnLoader(yaml.SafeLoader):
        pass

    for tag in ("!Ref", "!Sub", "!GetAtt", "!Join"):
        CfnLoader.add_constructor(tag, lambda loader, node: loader.construct_scalar(node))

    doc = yaml.load(TEMPLATE_PATH.read_text(), Loader=CfnLoader)
    resources = doc["Resources"]
    assert {"AudioBucket", "RecipesTable", "HttpApi", "UploadUrlFunction", "CreateRecipeFunction", "ProcessRecipeFunction", "GetRecipeFunction"} <= set(resources)
    # Ensure AWS_REGION is never declared in Lambda env vars (reserved by AWS Lambda).
    env_vars = doc["Globals"]["Function"]["Environment"]["Variables"]
    assert "AWS_REGION" not in env_vars
    assert "BEDROCK_MODEL_ID" in env_vars
    assert "BEDROCK_REGION" in env_vars
