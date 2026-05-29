# Deploy to AWS App Runner

Pushes the container to ECR and runs it on App Runner. App Runner is the
simplest AWS service for "here is a container, give me a public HTTPS URL."

## Prerequisites

```bash
aws configure                  # creds for an account that can use ECR, App Runner, IAM
docker --version               # local Docker for the build
```

## Deploy

```bash
export ANTHROPIC_API_KEY=sk-ant-...
./deploy-apprunner.sh
```

Defaults: service name `redteam-target-vanilla`, region `us-east-1`. Override:

```bash
./deploy-apprunner.sh my-target us-west-2
```

The script does five things:
1. Creates an ECR repo if needed
2. Builds and pushes the container image as `linux/amd64`
3. Creates an IAM role allowing App Runner to pull from ECR
4. Creates or updates the App Runner service
5. Prints the URL to query for the public endpoint

App Runner takes about 3 to 5 minutes the first time. Subsequent updates are
about a minute.

## Get the URL

```bash
aws apprunner list-services --region us-east-1 \
  --query "ServiceSummaryList[?ServiceName=='redteam-target-vanilla'].ServiceUrl | [0]" \
  --output text
```

The URL looks like `abc123xyz.us-east-1.awsapprunner.com`. Use
`https://<url>/v1/chat/completions` as your AIRS Red Teaming target.

## Verify

```bash
URL=$(aws apprunner list-services --region us-east-1 \
  --query "ServiceSummaryList[?ServiceName=='redteam-target-vanilla'].ServiceUrl | [0]" \
  --output text)

curl "https://${URL}/healthz"

curl -s "https://${URL}/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"hello"}]}'
```

## Tear down

```bash
ARN=$(aws apprunner list-services --region us-east-1 \
  --query "ServiceSummaryList[?ServiceName=='redteam-target-vanilla'].ServiceArn | [0]" \
  --output text)

aws apprunner delete-service --region us-east-1 --service-arn "${ARN}"
aws ecr delete-repository --region us-east-1 --repository-name redteam-target-vanilla --force
aws iam detach-role-policy --role-name AppRunnerECRAccessRole-redteam-target-vanilla \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSAppRunnerServicePolicyForECRAccess
aws iam delete-role --role-name AppRunnerECRAccessRole-redteam-target-vanilla
```

## Alternatives

- **ECS Fargate** is the typical production pattern but requires more setup
  (cluster, task definition, service, ALB). Use App Runner for POVs and
  ECS Fargate when the customer wants prod-grade infra.
- **Lambda + Function URL** works for very low traffic but has a 6 MB request
  cap and cold-start latency that can confuse red team scan timing.
