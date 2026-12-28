from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="SCOPE_",
        env_file=".env",
        extra="ignore",
    )

    app_name: str = "Scope"
    environment: Literal["development", "test", "staging", "production"] = "development"
    api_prefix: str = "/v1"
    database_url: str = "sqlite+aiosqlite:///./scope.db"
    database_pool_size: int = 10
    database_max_overflow: int = 20
    database_pool_timeout_seconds: int = 15
    database_pool_recycle_seconds: int = 1800
    jwt_secret: SecretStr = SecretStr("")
    jwt_issuer: str = "scope"
    jwt_audience: str = "scope-api"
    jwt_max_lifetime_seconds: int = 86_400
    image_fingerprint_key: SecretStr = SecretStr("")
    upload_max_bytes: int = 10_000_000
    upload_max_pixels: int = 20_000_000
    min_image_edge: int = 512
    vision_analysis_max_edge: int = 1024
    inspection_concurrency_limit: int = 4
    rate_limit_enabled: bool = True
    rate_limit_requests: int = 120
    rate_limit_window_seconds: int = 60
    docs_enabled: bool = True
    model_manifest_path: str | None = None

    @model_validator(mode="after")
    def validate_runtime_configuration(self) -> Settings:
        if not self.api_prefix.startswith("/") or self.api_prefix.endswith("/"):
            raise ValueError("The API prefix must start with one slash and omit a trailing slash.")
        if self.upload_max_bytes < 1024 or self.upload_max_pixels < 1:
            raise ValueError("Image upload limits must be positive and non-trivial.")
        if self.min_image_edge < 1:
            raise ValueError("The minimum image edge must be positive.")
        if self.vision_analysis_max_edge < 64 or self.vision_analysis_max_edge > 4096:
            raise ValueError("The vision analysis edge bound must be between 64 and 4096.")
        if self.inspection_concurrency_limit < 1 or self.inspection_concurrency_limit > 64:
            raise ValueError("The inspection concurrency limit is out of range.")
        if self.rate_limit_requests < 1 or self.rate_limit_window_seconds < 1:
            raise ValueError("Rate-limit settings must be positive.")
        if self.jwt_max_lifetime_seconds < 1:
            raise ValueError("The maximum token lifetime must be positive.")
        if self.database_pool_size < 1 or self.database_max_overflow < 0:
            raise ValueError("Database pool sizing is invalid.")
        if self.database_pool_timeout_seconds < 1 or self.database_pool_recycle_seconds < 0:
            raise ValueError("Database pool timing is invalid.")
        if self.environment == "production":
            if not self.database_url.startswith("postgresql+asyncpg://"):
                raise ValueError("Production requires PostgreSQL with the async driver.")
            if len(self.jwt_secret.get_secret_value()) < 32:
                raise ValueError("Production JWT signing material must be at least 32 characters.")
            if len(self.image_fingerprint_key.get_secret_value()) < 32:
                raise ValueError("Production fingerprint material must be at least 32 characters.")
            if self.docs_enabled:
                raise ValueError("Interactive API documentation must be disabled in production.")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
