# Submission Form Copy-Paste Answers

> **Before submitting:** Right now, no AWS stack is deployed from this machine (all services are implemented in code + `backend/template.yaml` + `frontend/amplify.yml`, and tested locally with mocks). Deploy first, verify each live service, then paste these answers unchanged.

---

## Which AWS services did you use?

*(Order below puts core runtime services first; if you deploy only backend first, remove AWS Amplify until hosted.)*

```text
Amazon S3, Amazon Transcribe, Amazon EventBridge, AWS Lambda, Amazon Bedrock, Amazon DynamoDB, Amazon API Gateway, AWS IAM, AWS Amplify
```

*(Note: Once deployed, verify each one in your AWS Console before submitting. Do **not** list Amazon Polly—it is not implemented.)*

---

## How did you use them?

*(99 words — plain language, strictly factual)*

> Users upload or record a Hinglish cooking clip directly to **Amazon S3** using a presigned URL from **API Gateway** and **AWS Lambda**. A second Lambda saves the job in **Amazon DynamoDB** and starts **Amazon Transcribe (`hi-IN`)** to capture word-level timestamps. When transcription finishes, **EventBridge** (with a fallback async invoke from the polling endpoint) triggers a Python processor Lambda that runs an open-source **Strands Agents** workflow on **Amazon Bedrock**. Using a custom quantity-estimation tool and Pydantic structured output, it saves ingredients, confidence badges, sensory cues, timers, and a WhatsApp follow-up message back to DynamoDB. **AWS Amplify** hosts the Next.js frontend.

---

## Which AWS open-source tools did you use?

```text
Strands Agents (strands-agents Python SDK), AWS SAM (template.yaml / SAM CLI workflow), Boto3 / Botocore (AWS SDK for Python)
```

*(Honest note: `strands-agents` and `boto3` are installed in `backend/requirements.txt` and tested locally. `backend/template.yaml` is written for AWS SAM, though `sam` CLI is not installed on this local machine yet.)*

---

## Links (replace placeholders after deploying)

- **Live link:** `<DEPLOYED_AMPLIFY_URL>` *(not deployed yet)*
- **Repo link:** `https://github.com/Anurag-M1/Dadi-Ki-Awaaz-Recipe-App`
