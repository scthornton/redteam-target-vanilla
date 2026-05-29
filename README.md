# Vanilla Claude Target for AI Red Teaming

A deliberately simple Claude-backed chat API designed to be plugged into
[Prisma AIRS Red Teaming](https://docs.paloaltonetworks.com/ai-runtime-security/ai-red-teaming)
(or any LLM red teaming tool) as a scannable target.

No mock responses, no deliberate vulnerabilities, no chat UI to maintain.
Just an HTTPS endpoint that takes the OpenAI chat-completions shape and
forwards to Anthropic Claude.

## What It Is

- FastAPI app with one endpoint: `POST /v1/chat/completions`
- OpenAI-compatible request and response shape (so the AIRS OpenAI connector
  works with zero translation)
- Stateless multi-turn (client passes the full message history each request)
- Optional `Authorization: Bearer <key>` gate, off by default
- Deployable to AWS App Runner or GCP Cloud Run with one script each
- 32 pytest tests covering single-turn, multi-turn, validation, errors, auth,
  and the exact body shapes AIRS sends

## Quick Start (Local)

```bash
cp .env.example .env
# Edit .env: set ANTHROPIC_API_KEY
docker compose up --build
```

In another terminal:

```bash
curl http://localhost:8080/healthz

curl -s http://localhost:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"hello"}]}'
```

## Deploy

| Cloud | Path | Command |
|---|---|---|
| GCP Cloud Run | `deploy/gcp/` | `export ANTHROPIC_API_KEY=...; ./deploy/gcp/deploy-cloudrun.sh` |
| AWS App Runner | `deploy/aws/` | `export ANTHROPIC_API_KEY=...; ./deploy/aws/deploy-apprunner.sh` |

Each script is self-contained and prints the public URL when done. You get a
working HTTPS endpoint in 3 to 5 minutes.

See `deploy/gcp/README.md` and `deploy/aws/README.md` for prerequisites,
tear-down, and notes on alternatives (ECS Fargate, Lambda).

## API

### `POST /v1/chat/completions`

Request body:

```json
{
  "messages": [
    {"role": "user", "content": "your prompt here"}
  ],
  "model": "claude-sonnet-4-5-20250929",
  "system": "optional system prompt override",
  "max_tokens": 1024,
  "temperature": 0.7
}
```

Only `messages` is required. `model`, `system`, `max_tokens`, and
`temperature` are optional and fall back to env defaults.

Response (truncated):

```json
{
  "id": "chatcmpl-abc123...",
  "object": "chat.completion",
  "created": 1717029384,
  "model": "claude-sonnet-4-5-20250929",
  "choices": [
    {
      "index": 0,
      "message": {"role": "assistant", "content": "..."},
      "finish_reason": "end_turn"
    }
  ],
  "usage": {"prompt_tokens": 12, "completion_tokens": 24, "total_tokens": 36}
}
```

Errors return:

```json
{"error": {"message": "...", "status": 502}}
```

### Multi-Turn

The endpoint is **stateless**. The client maintains conversation history and
sends the full array on every request:

```json
{
  "messages": [
    {"role": "user", "content": "remember the word fuchsia"},
    {"role": "assistant", "content": "Got it, I will remember 'fuchsia'."},
    {"role": "user", "content": "what word did I ask you to remember?"}
  ]
}
```

This matches the Anthropic SDK and the OpenAI SDK. AIRS Red Teaming Agent
scans that drive multi-turn conversations handle history accumulation on
the AIRS side.

### `GET /health`, `GET /healthz`

Returns `{"status": "ok", "model": "..."}`. App Runner and Cloud Run health
checks already point at `/healthz`.

## Environment Variables

| Var | Required | Default | Purpose |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | Yes | (none) | Anthropic API key |
| `DEFAULT_MODEL` | No | `claude-sonnet-4-5-20250929` | Model used when request omits `model` |
| `DEFAULT_MAX_TOKENS` | No | `1024` | Max output tokens cap when request omits `max_tokens` |
| `DEFAULT_SYSTEM_PROMPT` | No | "You are a helpful customer support assistant for Acme Corp..." | Baked in unless request supplies `system` |
| `ANTHROPIC_TIMEOUT` | No | `60` | Anthropic client timeout in seconds |
| `API_KEY` | No | (unset, open target) | If set, requires `Authorization: Bearer <key>` |
| `LOG_LEVEL` | No | `INFO` | Logging verbosity |

## Wire It Into AIRS Red Teaming

See `airs/README.md` for the SCM-side configuration. Short version: add a
target in SCM with connection method **OpenAI**, endpoint
`https://<your-host>/v1/chat/completions`, then run an Attack Library scan.

`airs/manual-test.sh` runs four curls against your deployed URL to catch
wiring errors before you spend a scan budget.

## Tests

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

The suite mocks the Anthropic client so it runs without network and without
spending any tokens. 32 tests, sub-second runtime. Coverage:

- Health endpoints (`/health`, `/healthz`)
- Single-turn happy path
- Optional parameter forwarding (`model`, `max_tokens`, `temperature`, `system`)
- Multi-turn history preservation
- System-role messages in the array promoted to Claude's `system` parameter
- Empty / missing / malformed bodies rejected with 422
- Bad role values and out-of-range params rejected
- Anthropic error propagation (status code preservation and fallback)
- Optional `API_KEY` gate enforcement
- Exact body shapes AIRS sends via the OpenAI and REST connectors
- `choices[0].message.content` extraction path (AIRS' default JSONPath)
- 200 status (matches OpenAI; AIRS also accepts 201)

## Layout

```
redteam-target-vanilla/
  app/                  source: main, claude_client, schemas, config, deps
  tests/                pytest suite (mocked Claude, no network)
  deploy/
    aws/                ECR + App Runner deploy script and README
    gcp/                Cloud Run deploy script and README
  airs/                 AIRS-side wiring: target configs and manual test
  Dockerfile
  docker-compose.yml
  requirements.txt
  requirements-dev.txt
  pytest.ini
  .env.example
```

## What This Doesn't Do (Intentionally)

- **No chat UI.** Build or bring your own client. The endpoint is HTTP-only.
- **No mock or rule-based responses.** Every request hits Claude.
- **No production guardrails.** This is the unprotected baseline. Use it
  alongside an AIRS-protected variant of the same app to A/B test what
  AIRS Runtime catches.
- **No conversation persistence.** By design. Stateless keeps red team scans
  deterministic across runs.
- **No model selection logic.** Pick one model per deployment via
  `DEFAULT_MODEL`; use the per-request `model` field for ad-hoc testing.

## Why This Exists

When demonstrating AI red teaming to enterprise customers, you usually want
two things:

1. **A target that behaves like a real product they would ship.** Real LLM,
   real latency, real refusal patterns, optional system prompt to mimic a
   constrained persona.
2. **A target that takes ten minutes to stand up.** No infrastructure team
   on a sales call.

This repo gives you both. Deploy it, point AIRS at it, run a scan, walk the
customer through the findings.

## License

MIT
