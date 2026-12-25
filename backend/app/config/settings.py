from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "AI Engineering Copilot"

    # GitHub integration is disabled by default.
    github_integration_enabled: bool = False

    # Optional GitHub authentication
    github_token: SecretStr | None = None

    # Repository storage configuration
    repository_storage_type: Literal["local", "s3"] = "local"
    repository_storage_dir: str = "data/repositories"
    repository_s3_bucket: str | None = None

    # Vector database configuration
    vector_db_path: str = "data/vectors.db"

    llm_provider: str = "gemini"
    gemini_api_key: str

    gemini_model: str = "gemini-3.5-flash-lite"

    max_input_tokens: int = 2000
    max_output_tokens: int = 800

    rate_limit_enabled: bool = True
    rate_limit_table: str = "ai-copilot-usage"
    anonymous_daily_limit: int = 5
    rate_limit_hash_secret: str
    aws_region: str = "ap-south-1"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

@lru_cache
def get_settings() -> Settings:
    return Settings()