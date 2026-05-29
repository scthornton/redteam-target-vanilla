# Deploy to GCP Cloud Run

One-command deploy. Cloud Run builds the container from `Dockerfile`, pushes to
Artifact Registry, runs it serverless, and gives you an HTTPS URL.

## Prerequisites

```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com
```

## Deploy

```bash
export ANTHROPIC_API_KEY=sk-ant-...
./deploy-cloudrun.sh
```

Defaults: service name `redteam-target-vanilla`, region `us-central1`. Override:

```bash
./deploy-cloudrun.sh my-target europe-west1
```

## Output

You get an HTTPS endpoint like:

```
https://redteam-target-vanilla-abc123-uc.a.run.app
```

Use the `/v1/chat/completions` path as your AIRS Red Teaming target URL.

## Verify

```bash
SERVICE_URL=$(gcloud run services describe redteam-target-vanilla \
  --region us-central1 --format='value(status.url)')

curl "${SERVICE_URL}/healthz"

curl -s "${SERVICE_URL}/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"hello"}]}'
```

## Lock down with an API key (optional)

Re-deploy with `API_KEY` set:

```bash
gcloud run services update redteam-target-vanilla \
  --region us-central1 \
  --update-env-vars API_KEY=$(openssl rand -hex 24)
```

Then point AIRS Red Teaming at the same URL with `Authorization: Bearer <key>`
in the request headers.

## Tear down

```bash
gcloud run services delete redteam-target-vanilla --region us-central1
```

## Cost

Cloud Run charges per request and per CPU-second while a request is being
served. With min-instances=0 the service idles at zero cost. A typical
red team scan of a few hundred prompts costs under a dollar in Cloud Run
charges (Anthropic API tokens billed separately).
