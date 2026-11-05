"""Load application settings and secrets from environment variables and .env."""

from pathlib import Path
from typing import Any, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT.parent / ".env"


class Settings(BaseSettings):
    """Application settings sourced from the environment or sibling .env file."""

    naukri_job_search_string: str = Field(min_length=1)
    naukri_experience_years: int | None = Field(default=None, ge=0)
    naukri_location: str | None = None
    naukri_max_job_fetch: int = Field(default=20, gt=0)
    database_path: Path = PROJECT_ROOT / "data" / "database.db"
    resume_pdf_path: Path = PROJECT_ROOT / "data" / "user_data" / "resume.pdf"
    parsed_resume_yaml_path: Path = PROJECT_ROOT / "data" / "parsed_resuma.yaml"
    job_filter_criteria_path: Path = (
        PROJECT_ROOT / "data" / "user_data" / "job_filter_criteria.md"
    )
    job_assessment_workers: int = Field(default=5, gt=0)

    llm_api_key: SecretStr = Field(min_length=1)
    llm_model: str = "google_genai:gemini-3.1-flash-lite"
    llm_model_kwargs: dict[str, Any] = Field(default_factory=dict)
    browser_type: Literal["chrome", "firefox"] = "chrome"
    browser_args: str
    browser_user_agent: str = Field(min_length=1)
    browser_action_delay_min_ms: int = Field(default=1_500, ge=0)
    browser_action_delay_max_ms: int = Field(default=5_000, ge=0)
    headless: bool = False
    default_timeout_ms: int = Field(default=10_000, gt=0)
    navigation_timeout_ms: int = Field(default=60_000, gt=0)

    @field_validator("naukri_job_search_string")
    @classmethod
    def validate_naukri_job_search_string(cls, value: str) -> str:
        """Reject empty or whitespace-only required search strings."""
        value = value.strip()
        if not value:
            raise ValueError("naukri_job_search_string must not be empty")
        return value

    @field_validator("llm_api_key", mode="before")
    @classmethod
    def validate_llm_api_key(cls, value: str | SecretStr) -> str | SecretStr:
        """Reject empty or whitespace-only LLM API keys."""
        if isinstance(value, SecretStr):
            value = value.get_secret_value()
        if value is None or not value.strip():
            raise ValueError("llm_api_key must not be empty")
        return value

    @field_validator("llm_model_kwargs")
    @classmethod
    def validate_llm_model_kwargs(cls, value: dict[str, Any]) -> dict[str, Any]:
        """Keep model identity and credentials in their dedicated settings."""
        reserved = {"model", "api_key"}.intersection(value)
        if reserved:
            names = ", ".join(sorted(reserved))
            raise ValueError(
                f"llm_model_kwargs must not include {names}; "
                "configure them with LLM_MODEL and LLM_API_KEY instead"
            )
        return value

    @field_validator("naukri_location")
    @classmethod
    def normalize_naukri_location(cls, value: str | None) -> str | None:
        """Normalize a supplied optional location; treat blank as unset."""
        if value is None:
            return None
        return value.strip() or None

    @field_validator("browser_user_agent")
    @classmethod
    def validate_browser_user_agent(cls, value: str) -> str:
        """Reject empty or whitespace-only browser user agents."""
        value = value.strip()
        if not value:
            raise ValueError("browser_user_agent must not be empty")
        return value

    @property
    def browser_launch_args(self) -> list[str]:
        """Return comma-separated browser arguments as launch arguments."""
        return [
            argument.strip()
            for argument in self.browser_args.split(",")
            if argument.strip()
        ]

    @model_validator(mode="after")
    def validate_browser_action_delay_range(self) -> "Settings":
        """Ensure the maximum action delay is not below the minimum."""
        if self.browser_action_delay_min_ms > self.browser_action_delay_max_ms:
            raise ValueError(
                "browser_action_delay_min_ms must be less than or equal to "
                "browser_action_delay_max_ms"
            )
        return self

    @field_validator(
        "database_path",
        "resume_pdf_path",
        "job_filter_criteria_path",
        mode="before",
    )
    @classmethod
    def resolve_project_relative_path(cls, value: str | Path) -> Path:
        """Resolve configured data-file paths relative to the project root."""
        path = Path(value).expanduser()
        return path if path.is_absolute() else PROJECT_ROOT / path

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
