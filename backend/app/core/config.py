from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
DATABASE_DIR = BACKEND_DIR / "data"


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_prefix="ROOT_AI_",
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Root AI API"
    app_version: str = "0.0.1"
    environment: Literal["development", "testing", "production"] = "development"
    debug: bool = True

    api_v1_prefix: str = "/api/v1"

    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    database_url: str = f"sqlite:///{(DATABASE_DIR / 'root_ai.db').resolve()}"

    jwt_secret_key: SecretStr = SecretStr(
        "development-only-secret-key-change-before-production-123456"
    )
    access_token_expire_minutes: int = Field(default=15, gt=0, le=60)

    # Shared inference configuration.
    provider_timeout_seconds: float = Field(default=120.0, gt=0)

    # vLLM configuration.
    vllm_base_url: str = "http://localhost:8001/v1"
    vllm_api_key: SecretStr = SecretStr("not-needed")

    # Ollama OpenAI-compatible API configuration.
    ollama_base_url: str = "http://localhost:11434/v1"
    ollama_api_key: SecretStr = SecretStr("ollama")

    # Temporary compatibility for the existing generation API.
    # Remove when the new generation implementation replaces it.
    inference_base_url: str = "http://localhost:8001/v1"
    inference_api_key: SecretStr = SecretStr("not-needed")
    inference_model: str = "your-model-id"
    inference_connect_timeout_seconds: float = Field(default=10.0, gt=0)
    inference_read_timeout_seconds: float = Field(default=120.0, gt=0)

    @model_validator(mode="after")
    def validate_security_configuration(self) -> Settings:
        """Reject insecure authentication configuration in production."""

        if self.environment == "production":
            secret = self.jwt_secret_key.get_secret_value()

            if secret.startswith("development-only-") or len(secret) < 32:
                raise ValueError(
                    "A strong ROOT_AI_JWT_SECRET_KEY is required in production."
                )

        return self


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings."""

    return Settings()


settings = get_settings()
