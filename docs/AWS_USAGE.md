# Built on AWS — Evidence-Based Audit (`Dadi ki Awaaz`)

## Where AWS Fits

When a user records or uploads a Hinglish cooking clip, **Amazon S3** stores the audio via presigned URLs, **Amazon Transcribe (`hi-IN`)** converts speech into word-timestamped JSON, and **EventBridge** triggers an **AWS Lambda** function running a **Strands Agents** agent on **Amazon Bedrock** to emit a validated structured recipe into **Amazon DynamoDB**. The **AWS Amplify**–hosted Next.js frontend talks to **API Gateway (HTTP API)** to start jobs, poll status, and play back the elder's exact audio moments.

> **Honest deployment note:** All cloud resources and handlers below are implemented in code and AWS SAM (`backend/template.yaml`), and unit-tested locally with mocked AWS clients. **No live AWS stack, `samconfig.toml`, `.env.local`, or Amplify deployment URL exists in this repository yet**, so AWS cloud services are marked honestly as not yet deployed.

---

## AWS Service, Open-Source Tool & Feature Inventory

| Service / Feature | Purpose in this project | Evidence (file path) | Status |
| --- | --- | --- | --- |
| **Amazon S3** (presigned `PUT`/`GET` URLs, SSE-AES256, public access blocked, 30-day lifecycle expiry, CORS) | Direct browser upload of raw audio/video clips (`uploads/{recipe_id}{ext}`), Transcribe output JSON (`transcripts/{recipe_id}.json`), and 1-hour presigned audio playback URLs for **Hear dadi**. | `backend/template.yaml`, `backend/src/handlers/upload_url.py`, `backend/src/handlers/create_recipe.py`, `backend/src/handlers/get_recipe.py`, `backend/src/handlers/process_recipe.py`, `frontend/src/lib/api.ts` | Not deployed yet *(code + IaC ready)* |
| **Amazon Transcribe** (`hi-IN`, word-level timestamps) | Transcribes uploaded Hindi/Hinglish recordings into JSON with `start_time`/`end_time` word items so ingredients and steps anchor to real millisecond audio ranges. | `backend/src/handlers/create_recipe.py`, `backend/src/handlers/get_recipe.py`, `backend/src/shared/transcribe_parser.py`, `backend/template.yaml` | Not deployed yet *(code + IaC ready)* |
| **Amazon EventBridge** (job state change rule) | Listens for `aws.transcribe` `Transcribe Job State Change` events (`COMPLETED`/`FAILED`, job prefix `dadi-`) and invokes `ProcessRecipeFunction` asynchronously, keeping extraction outside API Gateway's 29s timeout. | `backend/template.yaml`, `backend/src/handlers/process_recipe.py` | Not deployed yet *(code + IaC ready)* |
| **AWS Lambda** (`python3.12`, `arm64`, 4 functions) | Runs `upload_url`, `create_recipe`, `get_recipe` (includes async `InvocationType="Event"` fallback invoke if EventBridge lags), and `process_recipe` (180s timeout, 1024 MB memory). | `backend/template.yaml`, `backend/src/handlers/upload_url.py`, `backend/src/handlers/create_recipe.py`, `backend/src/handlers/get_recipe.py`, `backend/src/handlers/process_recipe.py` | Not deployed yet *(code + IaC ready)* |
| **Strands Agents** (`strands-agents>=1.0`, `@tool`, `structured_output_model`) | Open-source AWS agent SDK running the recipe extraction loop with custom tool `estimate_vague_quantity`, Pydantic `Recipe` structured output, and retry-once validation. | `backend/src/shared/agent.py`, `backend/src/shared/schema.py`, `backend/requirements.txt`, `backend/pyproject.toml` | Runs locally (open source) |
| **Amazon Bedrock** (`BedrockModel`, `BEDROCK_MODEL_ID`, `BEDROCK_REGION`) | LLM backend for the Strands agent; defaults to `apac.anthropic.claude-3-5-sonnet-20241022-v2:0` in `ap-south-1`. Configured via env vars (`BEDROCK_REGION` avoids Lambda's reserved `AWS_REGION`). | `backend/src/shared/agent.py`, `backend/template.yaml` | Not deployed yet *(code + IaC ready)* |
| **Amazon DynamoDB** (`PAY_PER_REQUEST`, PK `recipe_id`, conditional updates) | Stores recipe workflow state (`transcribing → structuring → ready \| failed`), error messages, and the structured `Recipe` (with `float ↔ Decimal` conversion). Conditional update prevents double Bedrock calls. | `backend/template.yaml`, `backend/src/shared/aws_utils.py`, `backend/src/handlers/create_recipe.py`, `backend/src/handlers/get_recipe.py`, `backend/src/handlers/process_recipe.py` | Not deployed yet *(code + IaC ready)* |
| **Amazon API Gateway** (HTTP API, CORS) | Exposes `POST /upload-url`, `POST /recipes`, and `GET /recipes/{id}` to the browser frontend. | `backend/template.yaml`, `frontend/src/lib/api.ts` | Not deployed yet *(code + IaC ready)* |
| **AWS IAM** (per-function scoped policies) | Separates permissions per Lambda (bucket prefix scoping on S3, single-table ARN on DynamoDB, single-function ARN on fallback invoke). Note: Transcribe actions use `*` and Bedrock uses region/account wildcard ARNs. | `backend/template.yaml` | Not deployed yet *(IaC ready)* |
| **AWS Amplify Hosting** (build spec only) | Defines Next.js build settings (`appRoot: frontend`, `npm ci`, `npm run build`, `.next` artifact output). | `frontend/amplify.yml` | Not deployed yet *(config ready)* |
| **AWS SAM** (`template.yaml` + `Makefile` targets) | Open-source IaC template and CLI workflow (`sam validate --lint`, `sam build`, `sam deploy --guided`) for provisioning the backend stack. (`sam` CLI is not installed in the current local machine.) | `backend/template.yaml`, `Makefile` | Runs locally (open source) *(template only; CLI not installed locally)* |
| **Boto3 / Botocore** | AWS SDK for Python used by the four Lambda handlers to call S3, DynamoDB, Transcribe, and Lambda. | `backend/requirements.txt`, `backend/src/handlers/*.py` | Runs locally (open source) |

> **Offline demo note:** Clicking **Try sample recipe** loads `frontend/public/samples/gajar-ka-halwa-recipe.json` and `frontend/public/samples/gajar-ka-halwa.m4a` (synthesized locally via macOS `say -v Lekha` and `afconvert`, not Amazon Polly) with zero AWS calls.

---

## Real Data Flow (Existing Components Only)

```mermaid
flowchart LR
    UI["Next.js Frontend (Amplify config)"]
    APIGW["API Gateway HTTP API"]
    S3["Amazon S3 Audio Bucket"]
    DDB["Amazon DynamoDB Recipes Table"]
    UploadFn["UploadUrl Lambda"]
    CreateFn["CreateRecipe Lambda"]
    GetFn["GetRecipe Lambda"]
    ProcFn["ProcessRecipe Lambda"]
    Transcribe["Amazon Transcribe (hi-IN)"]
    EB["EventBridge Rule"]
    Bedrock["Amazon Bedrock (Strands Agents)"]

    UI -->|"POST /upload-url"| APIGW --> UploadFn -->|"Presigned PUT"| S3
    UI -->|"PUT audio directly"| S3
    UI -->|"POST /recipes"| APIGW --> CreateFn
    CreateFn --> DDB
    CreateFn --> Transcribe
    Transcribe -->|"COMPLETED / FAILED"| EB --> ProcFn
    Transcribe -.->|"Transcript JSON"| S3
    UI -->|"GET /recipes/{id} (poll)"| APIGW --> GetFn
    GetFn --> DDB
    GetFn -.->|"Fallback async invoke"| ProcFn
    ProcFn --> S3
    ProcFn --> Bedrock
    ProcFn --> DDB
```

---

## Why These Services

- **Cost:** S3 lifecycle expiry (30 days), DynamoDB `PAY_PER_REQUEST`, HTTP API, EventBridge, and scale-to-zero Lambdas avoid idle charges for a hackathon workload.
- **Speed to build:** Presigned S3 URLs bypass backend file-upload plumbing, and a single SAM `template.yaml` defines the entire API, storage, events, and IAM policies together.
- **Hindi/Hinglish support:** Amazon Transcribe natively supports `hi-IN` with word-level timestamps, directly powering the **Hear dadi** clip buttons without building custom forced alignment.
- **Serverless scale & timeout safety:** Decoupling Transcribe completion via EventBridge (plus the `GET` fallback async invoke) keeps LLM extraction safely outside API Gateway's 29-second limit while DynamoDB conditional writes prevent duplicate runs.
- **Open-source Strands Agents:** `@tool` (`estimate_vague_quantity`) and Pydantic `structured_output_model=Recipe` keep the extraction logic clean, testable offline, and portable across Bedrock model IDs.

---

## Not Implemented Yet

- **Live AWS deployment:** No CloudFormation/SAM stack, `samconfig.toml`, live `ApiUrl`, or Amplify app URL exists in this repo yet.
- **Amazon Polly (`hi-IN`):** Read-aloud in Cooking Mode is deferred and has no code or IAM permissions.
- **Authentication / user accounts:** No Amazon Cognito or auth middleware; recipes are UUID-keyed.
- **SQS dead-letter queue / CloudWatch custom alarms:** Not defined in `backend/template.yaml`.
- **Tightened IAM resource ARNs for Bedrock & Transcribe:** `bedrock:InvokeModel*` currently scopes to `foundation-model/*` and `inference-profile/*`; `AllowedOrigin` defaults to `'*'` until the Amplify domain is set.
- **Split Lambda packaging:** All four Lambdas share `backend/src/` as `CodeUri` rather than isolating `strands-agents` into a Lambda Layer.
- **Browser end-to-end verification against live AWS:** Only mocked unit tests (9/9 passing) have been run so far.
