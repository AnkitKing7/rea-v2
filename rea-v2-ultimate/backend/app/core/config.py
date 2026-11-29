"""Application configuration using pydantic-settings."""

from functools import lru_cache
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "REA-v2-Ultimate"
    app_env: str = "development"
    debug: bool = True
    secret_key: str = Field(default="change-me-in-production-please")
    api_prefix: str = "/api/v1"

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://rea:rea_secure_password_change_me@localhost:5432/rea_v2"
    )

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # CORS
    allowed_origins: List[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )

    # AI Providers
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    openrouter_api_key: Optional[str] = None
    google_api_key: Optional[str] = None
    ollama_base_url: str = "http://localhost:11434"

    # GitHub
    github_token: Optional[str] = None

    # Security
    encryption_key: str = Field(default="change-me-32-byte-key-for-aes!!")

    # Worker limits
    max_concurrent_browser_sessions: int = 3
    max_ocr_workers: int = 2
    job_timeout_seconds: int = 1800

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_origins(cls, v):
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()
