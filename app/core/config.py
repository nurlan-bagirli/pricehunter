from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "PriceHunter"
    app_env: str = "development"
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"

    database_url: str | None = None
    app_api_token: str | None = None
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None

    default_country: str = "AZ"
    default_currency: str = "AZN"
    price_check_interval_minutes: int = 360
    request_timeout_seconds: int = 20
    user_agent: str = "PriceHunterAZ/0.1"


@lru_cache
def get_settings() -> Settings:
    return Settings()
