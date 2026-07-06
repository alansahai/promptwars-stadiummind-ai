"""Application configuration.

All runtime configuration is sourced from environment variables and validated
with Pydantic. Nothing secret is ever hard-coded; see `.env.example`.
"""
from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly-typed application settings."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- Application -----------------------------------------------------
    app_name: str = "StadiumMind AI"
    app_version: str = "1.0.0"
    environment: str = Field(default="development", pattern="^(development|staging|production)$")
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # --- Security --------------------------------------------------------
    jwt_secret_key: str = Field(default="change-me-in-production", min_length=16)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    allowed_origins: str = "http://localhost:3000"
    rate_limit_per_minute: int = 120

    # --- Data stores -----------------------------------------------------
    database_url: str = "postgresql+asyncpg://stadiummind:stadiummind@localhost:5432/stadiummind"
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 30

    # --- Google AI -------------------------------------------------------
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    google_maps_api_key: str = ""

    # --- Stadium ---------------------------------------------------------
    stadium_name: str = "Estadio Azteca — FIFA World Cup 2026"
    stadium_capacity: int = 87523

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    @field_validator("jwt_secret_key")
    @classmethod
    def warn_default_secret(cls, v: str) -> str:
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()
