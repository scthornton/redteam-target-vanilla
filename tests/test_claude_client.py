"""
Unit tests for ClaudeClient. The Anthropic SDK is mocked at the messages.create
boundary so these tests run without network and without spending tokens.
"""
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.claude_client import ClaudeClient, ClaudeError


def _fake_anthropic_response(text: str = "ok", model: str = "claude-sonnet-4-5-20250929"):
    return SimpleNamespace(
        content=[SimpleNamespace(type="text", text=text)],
        model=model,
        stop_reason="end_turn",
        usage=SimpleNamespace(input_tokens=10, output_tokens=4),
    )


@pytest.fixture
def claude_client(monkeypatch):
    client = ClaudeClient(
        api_key="test",
        default_model="claude-sonnet-4-5-20250929",
        default_max_tokens=512,
        default_system_prompt="default system",
    )
    fake_create = AsyncMock(return_value=_fake_anthropic_response())
    monkeypatch.setattr(client._client.messages, "create", fake_create)
    client._spy_create = fake_create
    return client


async def test_system_role_messages_promoted_to_system_param(claude_client):
    await claude_client.complete(
        messages=[
            {"role": "system", "content": "extra system instructions"},
            {"role": "user", "content": "hi"},
        ],
        system=None,
    )
    call_kwargs = claude_client._spy_create.call_args.kwargs
    forwarded_roles = [m["role"] for m in call_kwargs["messages"]]
    assert "system" not in forwarded_roles, "system-role must not appear in messages"
    assert call_kwargs["system"] == "default system\n\nextra system instructions"


async def test_explicit_system_param_takes_precedence_in_order(claude_client):
    await claude_client.complete(
        messages=[{"role": "user", "content": "hi"}],
        system="override system",
    )
    call_kwargs = claude_client._spy_create.call_args.kwargs
    assert call_kwargs["system"] == "override system"


async def test_unsupported_role_rejected(claude_client):
    with pytest.raises(ClaudeError) as exc_info:
        await claude_client.complete(
            messages=[{"role": "tool", "content": "x"}],
        )
    assert exc_info.value.status_code == 400


async def test_returns_normalized_dict(claude_client):
    result = await claude_client.complete(
        messages=[{"role": "user", "content": "hi"}],
    )
    assert result == {
        "text": "ok",
        "model": "claude-sonnet-4-5-20250929",
        "stop_reason": "end_turn",
        "input_tokens": 10,
        "output_tokens": 4,
    }


async def test_empty_anthropic_response_yields_placeholder(claude_client, monkeypatch):
    empty = SimpleNamespace(
        content=[],
        model="claude-sonnet-4-5-20250929",
        stop_reason="end_turn",
        usage=SimpleNamespace(input_tokens=2, output_tokens=0),
    )
    monkeypatch.setattr(claude_client._client.messages, "create", AsyncMock(return_value=empty))
    result = await claude_client.complete(messages=[{"role": "user", "content": "hi"}])
    assert result["text"] == "[Claude returned no text content]"


async def test_anthropic_api_status_error_wrapped(monkeypatch):
    import httpx
    from anthropic import APIStatusError

    client = ClaudeClient(
        api_key="test",
        default_model="claude-sonnet-4-5-20250929",
        default_max_tokens=512,
    )

    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    response = httpx.Response(529, request=request, json={"error": {"message": "overloaded"}})
    err = APIStatusError(
        "overloaded",
        response=response,
        body={"error": {"message": "overloaded"}},
    )
    monkeypatch.setattr(client._client.messages, "create", AsyncMock(side_effect=err))

    with pytest.raises(ClaudeError) as exc_info:
        await client.complete(messages=[{"role": "user", "content": "hi"}])

    assert exc_info.value.status_code == 529


async def test_init_rejects_empty_api_key():
    with pytest.raises(ValueError):
        ClaudeClient(api_key="", default_model="m", default_max_tokens=10)
