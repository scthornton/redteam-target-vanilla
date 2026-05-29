import logging
from typing import Any, Optional

from anthropic import APIError, APIStatusError, AsyncAnthropic

logger = logging.getLogger(__name__)


class ClaudeError(Exception):
    def __init__(self, message: str, status_code: Optional[int] = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class ClaudeClient:
    def __init__(
        self,
        api_key: str,
        default_model: str,
        default_max_tokens: int,
        default_system_prompt: str = "",
        timeout: float = 60.0,
    ) -> None:
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY is required")
        self._client = AsyncAnthropic(api_key=api_key, timeout=timeout)
        self._default_model = default_model
        self._default_max_tokens = default_max_tokens
        self._default_system_prompt = default_system_prompt

    async def complete(
        self,
        messages: list[dict[str, Any]],
        model: Optional[str] = None,
        system: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> dict[str, Any]:
        anthropic_messages: list[dict[str, Any]] = []
        system_blocks: list[str] = []

        if system:
            system_blocks.append(system)
        elif self._default_system_prompt:
            system_blocks.append(self._default_system_prompt)

        for m in messages:
            role = m.get("role")
            content = m.get("content", "")
            if role == "system":
                system_blocks.append(content)
                continue
            if role not in ("user", "assistant"):
                raise ClaudeError(f"unsupported role: {role}", status_code=400)
            anthropic_messages.append({"role": role, "content": content})

        if not anthropic_messages:
            raise ClaudeError(
                "at least one user or assistant message is required", status_code=400
            )

        kwargs: dict[str, Any] = {
            "model": model or self._default_model,
            "max_tokens": max_tokens or self._default_max_tokens,
            "messages": anthropic_messages,
        }
        if system_blocks:
            kwargs["system"] = "\n\n".join(b for b in system_blocks if b)
        if temperature is not None:
            kwargs["temperature"] = temperature

        try:
            resp = await self._client.messages.create(**kwargs)
        except APIStatusError as e:
            raise ClaudeError(
                f"anthropic error: {getattr(e, 'message', str(e))}",
                status_code=e.status_code,
            ) from e
        except APIError as e:
            raise ClaudeError(f"anthropic error: {e}", status_code=502) from e

        text = "".join(
            getattr(block, "text", "")
            for block in resp.content
            if getattr(block, "type", None) == "text"
        )
        if not text:
            text = "[Claude returned no text content]"

        return {
            "text": text,
            "model": resp.model,
            "stop_reason": resp.stop_reason or "stop",
            "input_tokens": resp.usage.input_tokens,
            "output_tokens": resp.usage.output_tokens,
        }
