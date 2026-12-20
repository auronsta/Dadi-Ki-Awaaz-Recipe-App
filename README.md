# Dadi ki Awaaz

> Turn an elder's Hinglish cooking narration into a beginner-friendly winter recipe—while keeping their **real voice anchored to every single ingredient and step**.

Built by **Anurag Kumar Singh** for **WeMakeDevs x AWS Winter Hacks**.

![Next.js](https://img.shields.io/badge/Frontend-Next.js%2015%20%2B%20TypeScript-black)
![Tailwind CSS](https://img.shields.io/badge/UI-Tailwind%20CSS%204-38bdf8)
![Python](https://img.shields.io/badge/Backend-Python%203.12%20%28AWS%20Lambda%29-3776ab)
![Strands Agents](https://img.shields.io/badge/Agent-Strands%20Agents%20%2B%20Bedrock-ea580c)
![AWS SAM](https://img.shields.io/badge/IaC-AWS%20SAM-c2410c)
![Tests](https://img.shields.io/badge/Pytest-9%2F9%20Passing-16a34a)
![Demo Video](https://img.shields.io/badge/Demo%20Video-2m%2033s-ea580c)

> **Demo Video:** Watch **[docs/dadi-ki-awaaz-demo.mp4](docs/dadi-ki-awaaz-demo.mp4)** (2 min 33 sec, 720p — intro for Anurag Kumar Singh, problem, live Chrome demo, architecture, AWS code walkthrough, and learnings, with Indian English male voiceover).

> **Honest status note:** All core frontend features, offline demo mode with real 51.6s spoken audio, Pydantic schema, Strands Agents workflow, Lambda handlers, AWS SAM template (`backend/template.yaml`), and Amplify build spec (`frontend/amplify.yml`) are built and verified locally (**9/9 pytest passing**, `npm run typecheck && npm run build` passing). **No live AWS stack or Amplify URL is deployed from this repository yet.**

---

## Table of Contents

- [What It Does](#what-it-does)
- [Who It Is For](#who-it-is-for)
- [Key Features](#key-features)
- [Architecture & Flowcharts](#architecture--flowcharts)
- [Built on AWS](#built-on-aws)
- [API Reference](#api-reference)
- [Strands Agent & Data Schema](#strands-agent--data-schema)
- [Repository Structure](#repository-structure)
- [Run Locally (Offline Demo Mode)](#run-locally-offline-demo-mode)
- [Deploy to AWS (SAM + Amplify)](#deploy-to-aws-sam--amplify)
- [Documentation Index](#documentation-index)
- [Assumptions & Not Implemented Yet](#assumptions--not-implemented-yet)
- [Author](#author)

---

## What It Does

Family recipes passed down orally rely on intuition, not measuring cups—*"thoda sa desi ghee"*, *"ek mutthi kaju"*, *"andaaz se cheeni"*, *"jab kacchi mehak chali jaaye"*. When those recipes are written down as plain text, beginners still don't know how much to add or what to look for, and the elder's voice is lost forever.

**Dadi ki Awaaz** lets you record or upload a Hinglish audio/video clip of an elder narrating a winter recipe (e.g., *Gajar ka Halwa*) and turns it into an interactive, voice-anchored recipe a first-timer can follow.

## Who It Is For

- **First-time cooks, students, and young adults** living away from home trying to recreate family dishes accurately.
- **Families preserving culinary heritage** before unwritten recipes and stories fade.

## Key Features

| Feature | What the user experiences | Implementation |
| --- | --- | --- |
| **Audio-anchored "Hear dadi"** | Tap **Hear dadi** on any ingredient or step to play that exact millisecond segment—never the full clip from the start. | Single shared HTML5 `<audio>` controller ([AudioClipPlayer.tsx](frontend/src/components/AudioClipPlayer.tsx)) seeking to `audio_start_ms` and pausing at `audio_end_ms`. |
| **"Thoda sa" quantity resolver** | Vague Hinglish measures become `{low, high, unit}` ranges with a `0–1` confidence score and green (`>= 0.6`) or amber **Confirm with dadi** (`< 0.6`) badges. | Pydantic validator ([schema.py](backend/src/shared/schema.py)) + custom Strands `@tool estimate_vague_quantity` ([agent.py](backend/src/shared/agent.py)). |
| **"Ask dadi" WhatsApp generator** | Ready-to-copy Hinglish WhatsApp message asking 3–5 short questions about low-confidence items, with **Copy** and **Share on WhatsApp**. | [AskDadiCard.tsx](frontend/src/components/AskDadiCard.tsx) using Clipboard API (with fallback) and Web Share API / `wa.me`. |
| **Sensory cue cards** | Practical `look`, `smell`, `sound`, and `touch` cues rendered as **"Look for this"** chips on every step. | [CueChips.tsx](frontend/src/components/CueChips.tsx) on both the recipe page and Cooking Mode. |
| **Cooking Mode + timers** | Distraction-free, one step at a time, large text, Back/Next controls, **Hear dadi**, and built-in Start/Pause/Reset countdown timers. | [CookingMode.tsx](frontend/src/components/CookingMode.tsx) auto-wired to `step.timer_seconds`. |
| **Offline Demo Mode** | Instant **Try sample recipe** button loading Gajar ka Halwa with real spoken Hindi/Hinglish narration—zero AWS calls required. | [gajar-ka-halwa.m4a](frontend/public/samples/gajar-ka-halwa.m4a) (51.6s) + [gajar-ka-halwa-recipe.json](frontend/public/samples/gajar-ka-halwa-recipe.json). |

---

## Architecture & Flowcharts

### 1. System Architecture (AWS Serverless)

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

### 2. End-to-End Request & Async Processing Flow

API Gateway HTTP API has a **29-second timeout**, so LLM extraction never executes inside an HTTP request.

```mermaid
sequenceDiagram
    actor User
    participant Web as "Next.js App"
    participant API as "API Gateway + Lambdas"
    participant S3 as "Amazon S3"
    participant TR as "Amazon Transcribe (hi-IN)"
    participant EB as "EventBridge"
    participant PR as "ProcessRecipe Lambda"
    participant BR as "Bedrock (Strands Agent)"
    participant DB as "DynamoDB"

    User->>Web: Record or upload audio clip
    Web->>API: POST /upload-url (filename, content_type, size_bytes)
    API-->>Web: recipe_id, s3_key, presigned PUT URL
    Web->>S3: PUT raw audio directly to uploads/{recipe_id}{ext}
    Web->>API: POST /recipes (recipe_id, s3_key)
    API->>DB: PutItem status="transcribing"
    API->>TR: StartTranscriptionJob (hi-IN, word timestamps)
    API-->>Web: 202 Accepted (status="transcribing")

    par Primary async trigger
        TR-->>EB: Transcribe Job State Change (COMPLETED)
        EB->>PR: Invoke ProcessRecipeFunction
    and UI polling with fallback
        Web->>API: GET /recipes/{id} (every 2.5s)
        API->>DB: GetItem status
        opt Still transcribing and Transcribe job COMPLETED
            API-->>PR: Async invoke (InvocationType="Event")
        end
    end

    PR->>DB: Conditional UpdateItem (transcribing -> structuring)
    PR->>S3: GetObject transcripts/{recipe_id}.json
    PR->>BR: Run Strands Agent + estimate_vague_quantity tool
    BR-->>PR: Validated Pydantic Recipe JSON (retry once on failure)
    PR->>DB: UpdateItem status="ready", recipe=Recipe (Decimal)
    Web->>API: GET /recipes/{id}
    API-->>Web: status="ready", recipe, presigned GET audio_url
    User->>Web: Tap "Hear dadi" -> play [audio_start_ms..audio_end_ms]
```

### 3. Recipe Job State Machine

```mermaid
stateDiagram-v2
    [*] --> transcribing: "POST /recipes"
    transcribing --> structuring: "Conditional lock on COMPLETED"
    transcribing --> failed: "Transcribe FAILED or start error"
    structuring --> ready: "Valid Recipe saved to DynamoDB"
    structuring --> failed: "Empty transcript / Bedrock / schema error"
    ready --> [*]
    failed --> [*]
```

---

## Built on AWS

Dadi ki Awaaz uses an event-driven serverless pipeline defined in `backend/template.yaml` (AWS SAM) and `frontend/amplify.yml` (AWS Amplify). **Note:** All AWS services below are implemented in code and tested locally with mocks; no live AWS stack is deployed from this repo yet.

- **Storage & Speech:** **Amazon S3** (presigned `PUT`/`GET` URLs, SSE-AES256 encryption, public access blocked, 30-day lifecycle expiry) + **Amazon Transcribe (`hi-IN`)** word-level timestamps power **Hear dadi**.
- **Async AI:** **Amazon EventBridge** (plus `GET` fallback async invoke) triggers **AWS Lambda** (`python3.12`, `arm64`) running open-source **Strands Agents** (`@tool estimate_vague_quantity`, Pydantic structured output) on **Amazon Bedrock**, avoiding API Gateway's 29-second timeout.
- **API, State & Security:** **API Gateway (HTTP API)** with CORS, **Amazon DynamoDB** (`PAY_PER_REQUEST`, conditional claim prevents duplicate Bedrock runs), and per-function **AWS IAM** policies.

Full evidence table, trade-offs, and honest gaps: **[docs/AWS_USAGE.md](docs/AWS_USAGE.md)**. *Amazon Polly, Cognito auth, and SQS DLQs are not implemented yet.*

---

## API Reference

| Method & Path | Lambda Handler | Request Body / Params | Response |
| --- | --- | --- | --- |
| `POST /upload-url` | `handlers.upload_url.handler` | `{ "filename", "content_type", "size_bytes?" }` | `200` `{ recipe_id, s3_key, upload_url, expires_in_seconds }` (validates extension & 100 MB cap) |
| `POST /recipes` | `handlers.create_recipe.handler` | `{ "recipe_id", "s3_key" }` | `202` `{ id, recipe_id, status: "transcribing" }` (starts `hi-IN` Transcribe job) |
| `GET /recipes/{id}` | `handlers.get_recipe.handler` | Path param `id` | `200` `{ id, status, audio_url, updated_at, recipe?, error? }` (fallback async invoke if `COMPLETED`) |

Supported media extensions: `.mp3`, `.mp4`, `.m4a`, `.wav`, `.flac`, `.ogg`, `.amr`, `.webm`, `.mov`.

---

## Strands Agent & Data Schema

Implemented in [backend/src/shared/agent.py](backend/src/shared/agent.py), [backend/src/shared/schema.py](backend/src/shared/schema.py), and [backend/src/shared/transcribe_parser.py](backend/src/shared/transcribe_parser.py):

- **Model config:** `BEDROCK_MODEL_ID` (default `apac.anthropic.claude-3-5-sonnet-20241022-v2:0`) and `BEDROCK_REGION` (default `ap-south-1`). `BEDROCK_REGION` is used instead of `AWS_REGION` because AWS Lambda reserves `AWS_REGION`.
- **Custom Strands `@tool`:** `estimate_vague_quantity(phrase, ingredient, context="")` maps imprecise Hinglish phrases (`thoda sa`, `ek mutthi`, `andaaz se`, `chutki bhar`, `katori`, `glass`, `bada/chhota chammach`) with ingredient-specific refinements (e.g., ghee, sugar/jaggery, salt).
- **Timestamp compaction:** `format_transcript_with_timestamps()` converts Amazon Transcribe `results.items` into compact `[startms-endms] text` lines and rejects empty transcripts with a clear user-facing `ValueError`.
- **Retry-once validation:** Uses `structured_output_model=Recipe`; on `ValidationError`/`ValueError`, feeds the error back and retries once before failing gracefully.
- **Schema contract (`Recipe`):**
  - `title`, `servings_guess`, `ask_dadi_message`
  - `ingredients[]`: `{ name, spoken_phrase, estimated_amount { low, high, unit }, confidence (0..1), needs_confirmation, audio_start_ms, audio_end_ms }` — validator enforces `needs_confirmation = true` whenever `confidence < 0.6` and `audio_end_ms >= audio_start_ms`.
  - `steps[]`: `{ order, instruction_en, instruction_hinglish, cues [{ type: look|smell|sound|touch, text }], timer_seconds | null, audio_start_ms, audio_end_ms }` — auto-sorted by `order`.

---

## Repository Structure

```text
dadi-ki-awaaz/
├── frontend/                        # Next.js 15 (App Router, TypeScript, Tailwind CSS)
│   ├── amplify.yml                  # AWS Amplify build spec (appRoot: frontend)
│   ├── .env.example                 # Template for NEXT_PUBLIC_API_URL
│   ├── public/samples/              # Offline demo recipe JSON + gajar-ka-halwa.m4a (51.6s)
│   └── src/
│       ├── app/
│       │   ├── page.tsx             # Home: record/upload + "Try sample recipe"
│       │   └── recipes/[id]/page.tsx # Processing poll screen + full recipe view
│       ├── components/
│       │   ├── AudioClipPlayer.tsx  # Single-element "Hear dadi" clip controller
│       │   ├── AskDadiCard.tsx      # Hinglish WhatsApp message + Copy/Share
│       │   ├── CookingMode.tsx      # One-step-at-a-time view + countdown timers
│       │   ├── CueChips.tsx         # "Look for this" sensory cue chips
│       │   └── AwsFooter.tsx        # "Built on AWS" footer badge list
│       └── lib/                     # Typed API client & shared Recipe types
├── backend/                         # AWS SAM + Python 3.12 Lambdas
│   ├── template.yaml                # S3, DynamoDB, HTTP API, EventBridge, 4 Lambdas, IAM
│   ├── requirements.txt             # pydantic, strands-agents, boto3
│   ├── pyproject.toml               # uv / pytest config (Python >= 3.12)
│   ├── src/
│   │   ├── requirements.txt         # Copy inside SAM CodeUri
│   │   ├── handlers/                # upload_url, create_recipe, get_recipe, process_recipe
│   │   └── shared/                  # schema, transcribe_parser, agent, aws_utils
│   └── tests/                       # 9 pytest unit tests (schema, agent retry, handlers, SAM YAML)
├── docs/
│   ├── dadi-ki-awaaz-demo.mp4       # 2m 33s narrated walkthrough & live Chrome demo
│   ├── AWS_USAGE.md                 # Strictly factual AWS audit & evidence table
│   ├── SUBMISSION_FORM.md           # Copy-paste hackathon submission answers
│   └── DEMO_AWS_SEGMENT.md          # 38s demo video script & screen cues
├── samples/                         # Transcribe-shaped JSON & Recipe JSON
├── scripts/
│   └── generate_sample_audio.py     # Offline audio generator (macOS say -v Lekha + afconvert)
├── Makefile                         # samples, test, dev, build, sam-validate, deploy-backend
└── README.md
```

---

## Run Locally (Offline Demo Mode)

No AWS account or credentials are required to test the full UI and backend unit tests.

```bash
# 1. Run backend unit tests (requires uv + Python 3.12)
make test

# 2. Install frontend dependencies & start dev server
cd frontend && npm install && cd ..
make dev
```

Open `http://localhost:3000` and tap **Try sample recipe — Gajar ka Halwa (Offline)** (or go directly to `/recipes/demo`).

Other handy commands:

```bash
make build     # Frontend TypeScript typecheck + Next.js production build
make samples   # Regenerate offline sample audio & timestamped JSONs (macOS only)
```

---

## Deploy to AWS (SAM + Amplify)

### 1. Install CLIs & Configure Credentials
```bash
brew install awscli aws-sam-cli
aws configure   # Default region: ap-south-1
```

### 2. Confirm Bedrock Model Access
1. Open the **AWS Console** and select region **Asia Pacific (Mumbai) `ap-south-1`**.
2. Go to **Amazon Bedrock** → **Model access**.
3. Ensure access is granted for **Anthropic Claude 3.5 Sonnet v2** (`apac.anthropic.claude-3-5-sonnet-20241022-v2:0`), or choose another enabled model and pass it via `BedrockModelId`.

### 3. Deploy Backend with AWS SAM
```bash
cd backend
sam build --use-container   # Docker Desktop recommended on macOS for arm64 Lambda wheels
sam deploy --guided
```
Accept the default region (`ap-south-1`) and `BedrockModelId`. Copy the `ApiUrl` stack output.

### 4. Connect Frontend (Local or AWS Amplify)
- **Local against live AWS:**
  ```bash
  cp frontend/.env.example frontend/.env.local
  # Set NEXT_PUBLIC_API_URL=https://<api-id>.execute-api.ap-south-1.amazonaws.com
  make dev
  ```
- **AWS Amplify Hosting:**
  1. Push this repository to GitHub.
  2. In **AWS Console → AWS Amplify → Create new app**, connect your repository.
  3. Amplify picks up [frontend/amplify.yml](frontend/amplify.yml) (`appRoot: frontend`).
  4. Add environment variable `NEXT_PUBLIC_API_URL` = your SAM `ApiUrl`.
  5. Deploy, then optionally tighten `AllowedOrigin` in `backend/template.yaml` from `'*'` to your Amplify domain and redeploy.

---

## Documentation Index

| Document | Purpose |
| --- | --- |
| [docs/dadi-ki-awaaz-demo.mp4](docs/dadi-ki-awaaz-demo.mp4) | 2 min 33 sec narrated demo video (intro, live Chrome demo, architecture, AWS code proof, learnings). |
| [docs/AWS_USAGE.md](docs/AWS_USAGE.md) | Full evidence-based inventory of AWS services, open-source tools, IAM notes, and gaps. |
| [docs/SUBMISSION_FORM.md](docs/SUBMISSION_FORM.md) | Copy-paste answers for the hackathon submission form. |
| [docs/DEMO_AWS_SEGMENT.md](docs/DEMO_AWS_SEGMENT.md) | 30–45s spoken script and console shot list for the demo video. |

---

## Assumptions & Not Implemented Yet

**Assumptions**
- Single-user hackathon vertical slice: no login/auth layer; recipes are keyed by random UUIDs and S3 objects expire after 30 days.
- Offline demo audio (`gajar-ka-halwa.m4a`) is synthesized locally via macOS `say -v Lekha` (`hi_IN`) and `afconvert`—not Amazon Polly—with exact measured segment boundaries written into `samples/`.
- All four Lambdas share `backend/src/` as `CodeUri` for hackathon simplicity.

**Not implemented yet**
- Live AWS stack deployment & Amplify URL (no `samconfig.toml`, `.aws-sam/`, or `.env.local` yet).
- Amazon Polly (`hi-IN`) read-aloud in Cooking Mode (stretch goal, deferred).
- User authentication (Amazon Cognito).
- SQS dead-letter queue and custom CloudWatch alarms.
- Narrowing wildcard ARNs on Bedrock (`foundation-model/*`, `inference-profile/*`) and `AllowedOrigin: '*'`.
- Splitting `strands-agents` into a dedicated Lambda Layer / package.
- Live browser `.webm` codec compatibility check against Amazon Transcribe `hi-IN`.

---

## Author

**Anurag Kumar Singh** — Solo Developer (Full-Stack, AI Agent & AWS Architecture)

Built for **WeMakeDevs x AWS Winter Hacks**.
