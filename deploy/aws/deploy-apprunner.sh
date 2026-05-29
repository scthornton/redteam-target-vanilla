#!/usr/bin/env bash
#
# Deploy the redteam target to AWS App Runner via ECR.
#
# Prerequisites:
#   - AWS CLI configured (`aws configure`)
#   - Docker installed and running
#   - ANTHROPIC_API_KEY exported in your shell
#
# Usage:
#   export ANTHROPIC_API_KEY=sk-ant-...
#   ./deploy-apprunner.sh [SERVICE_NAME] [REGION]
#
set -euo pipefail

SERVICE_NAME="${1:-redteam-target-vanilla}"
REGION="${2:-us-east-1}"

: "${ANTHROPIC_API_KEY:?ANTHROPIC_API_KEY must be set}"

PROJECT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$PROJECT_DIR"

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
REPO_URI="${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com/${SERVICE_NAME}"
IMAGE_TAG="${IMAGE_TAG:-$(date +%Y%m%d-%H%M%S)}"

echo "==> Ensuring ECR repository exists"
aws ecr describe-repositories --repository-names "${SERVICE_NAME}" --region "${REGION}" >/dev/null 2>&1 \
  || aws ecr create-repository --repository-name "${SERVICE_NAME}" --region "${REGION}" >/dev/null

echo "==> Logging in to ECR"
aws ecr get-login-password --region "${REGION}" \
  | docker login --username AWS --password-stdin "${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com"

echo "==> Building image for linux/amd64"
docker build --platform linux/amd64 -t "${SERVICE_NAME}:${IMAGE_TAG}" .
docker tag "${SERVICE_NAME}:${IMAGE_TAG}" "${REPO_URI}:${IMAGE_TAG}"
docker tag "${SERVICE_NAME}:${IMAGE_TAG}" "${REPO_URI}:latest"

echo "==> Pushing to ECR: ${REPO_URI}:${IMAGE_TAG}"
docker push "${REPO_URI}:${IMAGE_TAG}"
docker push "${REPO_URI}:latest"

echo "==> Ensuring access role for App Runner -> ECR"
ROLE_NAME="AppRunnerECRAccessRole-${SERVICE_NAME}"
ROLE_ARN=$(aws iam get-role --role-name "${ROLE_NAME}" --query 'Role.Arn' --output text 2>/dev/null || true)

if [ -z "${ROLE_ARN}" ]; then
  TRUST=$(cat <<'JSON'
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Service": "build.apprunner.amazonaws.com"},
    "Action": "sts:AssumeRole"
  }]
}
JSON
)
  ROLE_ARN=$(aws iam create-role \
    --role-name "${ROLE_NAME}" \
    --assume-role-policy-document "${TRUST}" \
    --query 'Role.Arn' --output text)
  aws iam attach-role-policy \
    --role-name "${ROLE_NAME}" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSAppRunnerServicePolicyForECRAccess
  echo "Waiting 10s for IAM propagation..."
  sleep 10
fi

echo "==> Creating or updating App Runner service"
EXISTING_ARN=$(aws apprunner list-services --region "${REGION}" \
  --query "ServiceSummaryList[?ServiceName=='${SERVICE_NAME}'].ServiceArn | [0]" \
  --output text)

SOURCE_CONFIG=$(cat <<JSON
{
  "ImageRepository": {
    "ImageIdentifier": "${REPO_URI}:${IMAGE_TAG}",
    "ImageRepositoryType": "ECR",
    "ImageConfiguration": {
      "Port": "8080",
      "RuntimeEnvironmentVariables": {
        "ANTHROPIC_API_KEY": "${ANTHROPIC_API_KEY}",
        "DEFAULT_MODEL": "${DEFAULT_MODEL:-claude-sonnet-4-5-20250929}",
        "LOG_LEVEL": "${LOG_LEVEL:-INFO}"
      }
    }
  },
  "AutoDeploymentsEnabled": false,
  "AuthenticationConfiguration": {
    "AccessRoleArn": "${ROLE_ARN}"
  }
}
JSON
)

if [ "${EXISTING_ARN}" = "None" ] || [ -z "${EXISTING_ARN}" ]; then
  echo "Creating new service..."
  aws apprunner create-service \
    --region "${REGION}" \
    --service-name "${SERVICE_NAME}" \
    --source-configuration "${SOURCE_CONFIG}" \
    --instance-configuration '{"Cpu":"1024","Memory":"2048"}' \
    --health-check-configuration '{"Protocol":"HTTP","Path":"/healthz","Interval":10,"Timeout":5,"HealthyThreshold":1,"UnhealthyThreshold":3}' \
    >/dev/null
else
  echo "Updating existing service ${EXISTING_ARN}..."
  aws apprunner update-service \
    --region "${REGION}" \
    --service-arn "${EXISTING_ARN}" \
    --source-configuration "${SOURCE_CONFIG}" \
    >/dev/null
fi

echo ""
echo "App Runner is provisioning. Watch status:"
echo "  aws apprunner list-services --region ${REGION} \\"
echo "    --query \"ServiceSummaryList[?ServiceName=='${SERVICE_NAME}']\""
echo ""
echo "Get the public URL once status is RUNNING:"
echo "  aws apprunner list-services --region ${REGION} \\"
echo "    --query \"ServiceSummaryList[?ServiceName=='${SERVICE_NAME}'].ServiceUrl | [0]\" --output text"
