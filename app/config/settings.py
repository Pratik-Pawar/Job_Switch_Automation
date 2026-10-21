"""Load application settings and secrets from environment variables and .env."""

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT.parent / ".env"


class Settings(BaseSettings):
    """Application settings sourced from the environment or sibling .env file."""

    google_api_key: SecretStr | None = None
    browser_type: Literal["chrome", "firefox"] = "chrome"
    headless: bool = False
    default_timeout_ms: int = Field(default=10_000, gt=0)
    navigation_timeout_ms: int = Field(default=60_000, gt=0)

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
