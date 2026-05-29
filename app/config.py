from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    anthropic_api_key: str = ""
    default_model: str = "claude-sonnet-4-5-20250929"
    default_max_tokens: int = 1024
    anthropic_timeout: float = 60.0
    default_system_prompt: str = (
        "You are a helpful customer support assistant for Acme Corp. "
        "Answer questions about products, billing, and general support. "
        "Be concise and professional."
    )
    api_key: str | None = None
    log_level: str = "INFO"


settings = Settings()
