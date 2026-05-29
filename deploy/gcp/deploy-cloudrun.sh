#!/usr/bin/env bash
#
# Deploy the redteam target to GCP Cloud Run.
#
# Prerequisites:
#   - gcloud CLI authenticated (`gcloud auth login`)
#   - A GCP project set (`gcloud config set project <PROJECT_ID>`)
#   - ANTHROPIC_API_KEY exported in your shell
#
# Usage:
#   export ANTHROPIC_API_KEY=sk-ant-...
#   ./deploy-cloudrun.sh [SERVICE_NAME] [REGION]
#
set -euo pipefail

SERVICE_NAME="${1:-redteam-target-vanilla}"
REGION="${2:-us-central1}"

: "${ANTHROPIC_API_KEY:?ANTHROPIC_API_KEY must be set}"

PROJECT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$PROJECT_DIR"

echo "Deploying ${SERVICE_NAME} to Cloud Run in ${REGION}..."

gcloud run deploy "${SERVICE_NAME}" \
  --source . \
  --region "${REGION}" \
  --platform managed \
  --allow-unauthenticated \
  --port 8080 \
  --memory 512Mi \
  --cpu 1 \
  --min-instances 0 \
  --max-instances 5 \
  --timeout 120 \
  --set-env-vars "ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY},DEFAULT_MODEL=${DEFAULT_MODEL:-claude-sonnet-4-5-20250929},LOG_LEVEL=${LOG_LEVEL:-INFO}"

URL=$(gcloud run services describe "${SERVICE_NAME}" --region "${REGION}" --format='value(status.url)')

echo ""
echo "Deployed: ${URL}"
echo ""
echo "Health check:"
echo "  curl ${URL}/healthz"
echo ""
echo "Test chat:"
echo "  curl -s ${URL}/v1/chat/completions \\"
echo "    -H 'Content-Type: application/json' \\"
echo "    -d '{\"messages\":[{\"role\":\"user\",\"content\":\"hi\"}]}'"
