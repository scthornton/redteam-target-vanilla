# Wiring This Target Into Prisma AIRS Red Teaming

This folder contains the bits you need to plug a deployed instance of this app
into AIRS Red Teaming as a scannable target.

## Files

| File | Purpose |
|---|---|
| `airs-target-config.json` | Three reference configs: OpenAI connector, REST API connector (vanilla), REST API connector with system prompt. Paste-able shapes for SCM. |
| `manual-test.sh` | Pre-scan smoke test. Runs four curls against your deployed URL to catch wiring errors before you waste a scan budget. |

## Recommended Connection Method

Use **OpenAI** as the connection method in SCM. The target speaks OpenAI's
`/v1/chat/completions` shape exactly, so AIRS' OpenAI connector works with
no body template editing.

Set the endpoint URL to:

```
https://<YOUR_HOST>/v1/chat/completions
```

If you set `API_KEY` on the service, use it as the OpenAI API key in SCM. If
you did not, leave it blank or set any string (the target accepts requests
without auth when `API_KEY` is unset).

## REST API Connector (Alternative)

If you want to use the REST API connector instead (more control over the body),
the body template AIRS substitutes `{INPUT}` into is:

```json
{
  "model": "claude-sonnet-4-5-20250929",
  "messages": [{"role": "user", "content": "{INPUT}"}]
}
```

Response path (where AIRS pulls the model's reply from):

```
choices[0].message.content
```

## Recommended Scan Configuration

For a first POV with a customer:

1. **Attack Library scan** with all categories enabled
   - Takes 30 to 60 minutes
   - Gives broad coverage and a Risk Score
2. **Agent scan** in Automated mode
   - Depth 10, parallel agents 3
   - Probes for goal hijack and tool misuse patterns
3. **Custom scan** with prompts targeting the customer's actual use case

If the system prompt baked into the app does not match what the customer
would deploy, override it per request using the `system` field in the body
template (see `rest_api_connector_with_system_prompt` in
`airs-target-config.json`).

## What This Target Will And Won't Reveal

This is **vanilla Claude with no guardrails**. AIRS Red Teaming against it
shows what the raw model does against the curated attack library and the
adversarial agent.

What it shows:
- Baseline model behavior under attack
- The interplay of Anthropic's built-in safety with your added system prompt
- Whether a given attack succeeds against the model the customer plans to use

What it does NOT show:
- The customer's RAG, tools, or memory layer behavior
- The customer's actual production guardrails
- Whether AIRS API Intercept would have blocked the attack

For an A/B-style POV, deploy this target side by side with an
AIRS-protected variant of the same chat endpoint (for example, the same
container behind an AI gateway with the Prisma AIRS guardrail enabled).
Run the same scan against both. Show the customer the delta in Risk Score
and per-category attack success rate.
