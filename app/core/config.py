from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_name: str = "Daily Stock"
    api_prefix: str = "/api"
    database_url: str = f"sqlite:///{ROOT_DIR / 'data' / 'daily_stock.sqlite'}"
    tushare_token: str | None = None
    doubao_api_key: str | None = None
    doubao_base_url: str | None = None
    doubao_model: str | None = None

    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
