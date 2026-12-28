from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="NAILSCOPE_",
        env_file=".env",
        extra="ignore",
    )

    app_name: str = "NailScope AI"
    environment: Literal["development", "test", "staging", "production"] = "development"
    api_prefix: str = "/v1"
    database_url: str = "postgresql+asyncpg://nailscope:nailscope@localhost:5432/nailscope"
    jwt_secret: SecretStr = SecretStr("")
    jwt_issuer: str = "nailscope"
    jwt_audience: str = "nailscope-api"
    image_fingerprint_key: SecretStr = SecretStr("")
    upload_max_bytes: int = 10_000_000
    upload_max_pixels: int = 20_000_000
    min_image_edge: int = 512
    docs_enabled: bool = True
    model_manifest_path: str | None = None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
