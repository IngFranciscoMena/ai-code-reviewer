from enum import Enum
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AIProviderName(str, Enum):
    OPENAI = "openai"
    OPENAI_COMPATIBLE = "openai_compatible"
    SIMULATED = "simulated"


class Settings(BaseSettings):
    app_name: str = "AI Code Reviewer"
    app_version: str = "0.1.0"
    debug: bool = False
    max_code_length: int = Field(default=10_000, gt=0)
    max_ast_nodes: int = Field(default=10_000, gt=0)
    max_ast_depth: int = Field(default=100, gt=0)
    skills_enabled: bool = True
    ai_provider: AIProviderName = AIProviderName.OPENAI
    ai_api_key: SecretStr = SecretStr("")
    ai_model: str = "openai/gpt-oss-120b"
    ai_base_url: str = "https://api.groq.com/openai/v1"
    ai_timeout: float = Field(default=60.0, gt=0)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("ai_base_url")
    @classmethod
    def validate_ai_base_url(cls, value: str) -> str:
        parsed_url = urlsplit(value)
        secure_url = parsed_url.scheme == "https" and parsed_url.hostname is not None
        local_http_url = (
            parsed_url.scheme == "http"
            and parsed_url.hostname in {"localhost", "127.0.0.1", "::1"}
        )
        if (
            not (secure_url or local_http_url)
            or parsed_url.username
            or parsed_url.password
            or parsed_url.query
            or parsed_url.fragment
        ):
            raise ValueError(
                "AI_BASE_URL must use HTTPS, or HTTP for a loopback host, without query or fragment"
            )
        return value.rstrip("/")


settings = Settings()
