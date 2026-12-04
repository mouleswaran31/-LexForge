from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for LexGuard AI (no ADK, no Cloud Run)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    environment: Literal["development", "production"] = "development"
    google_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    embedding_model: str = "gemini-embedding-001"
    embedding_dimensions: int = 768

    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""

    vite_api_base_url: str = "http://127.0.0.1:8000"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_upload_bytes: int = 10 * 1024 * 1024

    def cors_origin_list(self) -> list[str]:
        origins = [item.strip() for item in self.cors_origins.split(",") if item.strip()]
        if self.environment == "production":
            return [origin for origin in origins if origin != "*"]
        return origins

    @property
    def supabase_configured(self) -> bool:
        return bool(
            self.supabase_url.strip()
            and (self.supabase_service_role_key.strip() or self.supabase_anon_key.strip())
        )

    @property
    def gemini_configured(self) -> bool:
        return bool(self.google_api_key.strip())


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
