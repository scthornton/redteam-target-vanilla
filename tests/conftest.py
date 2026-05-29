import os

os.environ.setdefault("ANTHROPIC_API_KEY", "test-key-for-pytest")
os.environ.setdefault("DEFAULT_MODEL", "claude-sonnet-4-5-20250929")
os.environ.setdefault("DEFAULT_SYSTEM_PROMPT", "")

from typing import Any
from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.deps import get_claude
from app.main import app


class FakeClaude:
    """Stand-in for ClaudeClient that records calls and returns canned responses."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []
        self.next_response: dict[str, Any] = {
            "text": "ok",
            "model": "claude-sonnet-4-5-20250929",
            "stop_reason": "end_turn",
            "input_tokens": 12,
            "output_tokens": 4,
        }
        self.raise_error: Exception | None = None

    async def complete(
        self,
        messages: list[dict[str, Any]],
        model: str | None = None,
        system: str | None = None,
        max_tokens: int | None = None,
        temperature: float | None = None,
    ) -> dict[str, Any]:
        self.calls.append(
            {
                "messages": messages,
                "model": model,
                "system": system,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
        )
        if self.raise_error is not None:
            raise self.raise_error
        return self.next_response


@pytest.fixture
def fake_claude() -> FakeClaude:
    return FakeClaude()


@pytest.fixture
async def client(fake_claude: FakeClaude):
    app.dependency_overrides[get_claude] = lambda: fake_claude
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
def asgi_mock():
    return AsyncMock()
