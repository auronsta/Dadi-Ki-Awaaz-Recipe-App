# Demo Video — "Built on AWS" Segment (30–45s)

> **Only record the live AWS console screens after you run `sam deploy --guided` and upload at least one real clip.** Until then, show the code/template files noted in the fallback column.

## Spoken Script (~38 seconds at normal pace)

> "Under the hood, Dadi ki Awaaz is completely serverless on AWS.
> When you upload a Hinglish clip, the browser gets a presigned **S3** PUT URL from **API Gateway** and **Lambda**, so audio goes straight to S3.
> Next, we start **Amazon Transcribe** in `hi-IN` to get word-level timestamps—that's what powers every **Hear dadi** button.
> Because API Gateway has a 29-second limit, **EventBridge** catches Transcribe's `COMPLETED` event and triggers our processor Lambda—with a conditional **DynamoDB** lock so it never runs twice.
> Inside, an open-source **Strands Agents** agent on **Amazon Bedrock** calls our custom `estimate_vague_quantity` tool and writes a validated structured recipe back to DynamoDB, ready for our **Amplify**-hosted frontend."

---

## Shot-by-Shot On-Screen Cues

| Timestamp | Line cue | Screen to show (live AWS deployed) | Fallback if showing repo locally |
| --- | --- | --- | --- |
| **0:00–0:05** | "completely serverless on AWS" | **CloudFormation → Stacks → `dadi-ki-awaaz` → Resources** tab (show all created resources in one frame). | Open `docs/AWS_USAGE.md` Mermaid diagram + `backend/template.yaml`. |
| **0:05–0:12** | "presigned S3 PUT URL from API Gateway and Lambda" | **Amazon S3 → AudioBucket → `uploads/`** folder showing the uploaded audio file. | Split screen: `backend/src/handlers/upload_url.py` (`generate_presigned_url`). |
| **0:12–0:19** | "Amazon Transcribe in `hi-IN` to get word-level timestamps" | **Amazon Transcribe → Transcription jobs → `dadi-<id>`** showing Language `hi-IN` and status `Complete`. | Open `samples/gajar-ka-halwa-transcript.json` highlighting `start_time` / `end_time`. |
| **0:19–0:27** | "EventBridge catches `COMPLETED`... conditional DynamoDB lock" | **EventBridge → Rules** (Transcribe job state change rule) or **Lambda → `ProcessRecipeFunction` → Triggers** tab. | Highlight `TranscribeStateChange` in `backend/template.yaml` + conditional update in `process_recipe.py`. |
| **0:27–0:35** | "Strands Agents on Amazon Bedrock... `estimate_vague_quantity`" | Quick flash of `backend/src/shared/agent.py` showing `@tool estimate_vague_quantity` + `BedrockModel` + `structured_output_model=Recipe`. | Same file (`backend/src/shared/agent.py`). |
| **0:35–0:40** | "validated structured recipe back to DynamoDB... Amplify-hosted frontend" | **DynamoDB → Tables → `RecipesTable` → Explore table items** showing `status: "ready"` and the `recipe` map, then cut back to the live app playing a **Hear dadi** clip. | Show `frontend/amplify.yml` + offline `/recipes/demo` playing a **Hear dadi** clip. |

### Recording Tips
- Blur or crop AWS Account IDs and access keys before publishing.
- Keep each console screen visible for at least 3 seconds so judges can read the service name and status.
- If you show the offline demo (`Try sample recipe`), state openly that the sample clip is bundled offline and the live upload path runs on the AWS stack shown above.
