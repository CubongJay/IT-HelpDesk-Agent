from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    app_name: str = "Autonomous IT Helpdesk Agent"
    app_version: str = "1.0.0"

    database_url: str

    llm_provider: str = "moonshot"
    llm_model: str = "kimi-k2.6"
    moonshot_api_key: str | None = None
    moonshot_base_url: str = "https://moonshot.ai"
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    google_api_key: str | None = None

    langfuse_public_key: str | None = None
    langfuse_secret_key: str | None = None
    langfuse_host: str = "https://langfuse.com"

    @property
    def postgres_checkpoint_url(self) -> str:
        return self.database_url.replace("postgresql+psycopg://", "postgresql://")


@lru_cache
def get_settings() -> Settings:
    return Settings()
