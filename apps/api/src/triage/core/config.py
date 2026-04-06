from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: str = "development"
    log_level: str = "INFO"

    database_url: str = "postgresql+asyncpg://triage:triage@localhost:5432/triage"
    redis_url: str | None = "redis://localhost:6379/0"

    openai_api_key: str = ""
    openai_base_url: str | None = None
    llm_model_triage: str = "gpt-4o-mini"
    llm_model_response: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"

    api_keys: str = "dev-key-change-me"
    cors_origins: str = "http://localhost:5173"

    rag_top_k: int = 5
    triage_use_llm: bool = True

    @property
    def api_key_set(self) -> set[str]:
        return {k.strip() for k in self.api_keys.split(",") if k.strip()}

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


def sync_database_url(url: str | None = None) -> str:
    u = url or get_settings().database_url
    u = u.replace("postgresql+asyncpg://", "postgresql://")
    if u.startswith("postgresql://") and "+psycopg" not in u:
        u = "postgresql+psycopg://" + u[len("postgresql://") :]
    return u
