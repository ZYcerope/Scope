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
    jwt_secret: SecretStr = SecretStr("")
    jwt_issuer: str = "scope"
    jwt_audience: str = "scope-api"
    image_fingerprint_key: SecretStr = SecretStr("")
    upload_max_bytes: int = 10_000_000
    upload_max_pixels: int = 20_000_000
    min_image_edge: int = 512
    docs_enabled: bool = True
    model_manifest_path: str | None = None
    blood_kernel_enabled: bool = False
    blood_kernel_path: str | None = None

    @model_validator(mode="after")
    def validate_runtime_configuration(self) -> Settings:
        if self.upload_max_bytes < 1024 or self.upload_max_pixels < 1:
            raise ValueError("Image upload limits must be positive and non-trivial.")
        if self.min_image_edge < 1:
            raise ValueError("The minimum image edge must be positive.")
        if self.blood_kernel_enabled and not self.blood_kernel_path:
            raise ValueError("An executable path is required when the Blood kernel is enabled.")
        if self.environment == "production":
            if not self.database_url.startswith("postgresql+asyncpg://"):
                raise ValueError("Production requires PostgreSQL with the async driver.")
            if len(self.jwt_secret.get_secret_value()) < 32:
                raise ValueError("Production JWT signing material must be at least 32 characters.")
            if len(self.image_fingerprint_key.get_secret_value()) < 32:
                raise ValueError("Production fingerprint material must be at least 32 characters.")
            if self.blood_kernel_enabled:
                raise ValueError("The experimental Blood kernel is not permitted in production.")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
