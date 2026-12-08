from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """App settings, read from environment variables and the .env file."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "Rewire API"
    ENVIRONMENT: Literal["development", "test", "production"] = "development"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    API_V1_PREFIX: str = "/api/v1"

    # Used by `python main.py`
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    RELOAD: bool = False  # auto-restart on code changes (dev only)

    APPWRITE_ENDPOINT: str
    APPWRITE_PROJECT_ID: str
    APPWRITE_DATABASE_ID: str
    APPWRITE_USERS_TABLE_ID: str = "users"
    APPWRITE_API_KEY: str = Field(min_length=1)

    # Fail startup if Appwrite / the database can't be reached within this many seconds.
    STARTUP_CHECK_TIMEOUT_SECONDS: float = 10.0

    # Required, with no default, so the app never runs with a guessable secret.
    JWT_SECRET_KEY: str = Field(min_length=32)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15

    # JSON list in env, e.g. CORS_ORIGINS='["http://localhost:3000"]'
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
