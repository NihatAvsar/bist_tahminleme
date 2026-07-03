from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "BIST Pusula API"
    environment: str = "development"
    database_url: str = "mysql+pymysql://bist:bist@localhost:3306/bist?charset=utf8mb4"
    redis_url: str = "redis://localhost:6379/0"
    cors_origins: str = "http://localhost:3000"
    real_trading_enabled: bool = False
    data_provider: str = "mock"
    symbol_catalog_path: str = ""
    csv_data_dir: str = "./data/csv"
    csv_symbol_catalog_path: str = ""
    external_api_base_url: str | None = None
    external_api_key: str | None = None
    external_api_timeout: float = 10
    external_api_retries: int = 2
    redis_cache_enabled: bool = True

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()


DISCLAIMER = (
    "Bu çıktı yalnızca eğitim ve bilgilendirme amaçlıdır; "
    "yatırım tavsiyesi değildir."
)
