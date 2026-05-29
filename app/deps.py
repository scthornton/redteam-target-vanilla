from functools import lru_cache

from app.claude_client import ClaudeClient
from app.config import settings


@lru_cache(maxsize=1)
def get_claude() -> ClaudeClient:
    return ClaudeClient(
        api_key=settings.anthropic_api_key,
        default_model=settings.default_model,
        default_max_tokens=settings.default_max_tokens,
        default_system_prompt=settings.default_system_prompt,
        timeout=settings.anthropic_timeout,
    )
