"""Application settings loaded from environment variables and .env.local."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the API.

    Environment variable names are the upper-case field names, for example
    APP_ENV, PORT and DATABASE_URL. Values passed to the constructor win over
    environment variables and .env.local, which keeps tests predictable.
    """

    model_config = SettingsConfigDict(
        env_file=".env.local",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "bookanything-backend"
    app_version: str = "0.1.0"
    app_env: Literal["development", "test", "production"] = "development"
    port: int = 3001
    database_url: str | None = None
    log_level: str = "info"
    frontend_origins: str = "http://localhost:3000"


@lru_cache
def get_settings() -> Settings:
    """Returns the process-wide settings object."""
    return Settings()
