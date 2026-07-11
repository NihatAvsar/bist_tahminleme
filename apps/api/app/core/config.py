from functools import lru_cache

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Desteklenen DATA_PROVIDER değerleri
VALID_DATA_PROVIDERS = frozenset({"real", "yahoo"})

# Desteklenen REAL_DATA_PROVIDER değerleri
VALID_REAL_DATA_PROVIDERS = frozenset(
    {"finnet", "matriks", "foreks", "ideal", "dxfeed", "custom"}
)


class Settings(BaseSettings):
    app_name: str = "BIST Pusula API"
    environment: str = "development"
    app_env: str = "development"
    database_url: str = "mysql+pymysql://bist:bist@localhost:3306/bist?charset=utf8mb4"
    redis_url: str = "redis://localhost:6379/0"
    cors_origins: str = "http://localhost:3000"
    cors_allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    jwt_secret: str = "dev-change-me"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    real_trading_enabled: bool = False

    # ── Veri Sağlayıcı ─────────────────────────────────────────────────────
    # Geçerli değerler: yahoo | real
    data_provider: str = "yahoo"
    symbol_catalog_path: str = ""
    csv_data_dir: str = "./data/csv"
    csv_symbol_catalog_path: str = ""

    # Eski external provider — geriye dönük uyumluluk
    external_api_base_url: str | None = None
    external_api_key: str | None = None
    external_api_timeout: float = 10
    external_api_retries: int = 2

    # ── Gerçek Veri Sağlayıcı (DATA_PROVIDER=real) ────────────────────────
    # Desteklenen: finnet | matriks | foreks | ideal | dxfeed | custom
    real_data_provider: str = "custom"
    real_data_api_base_url: str | None = None
    real_data_api_key: str | None = None
    real_data_api_secret: str | None = None
    real_data_username: str | None = None
    real_data_password: str | None = None
    real_data_timeout_seconds: float = 10
    real_data_rate_limit_per_minute: int = 60
    real_data_is_delayed: bool = True
    real_data_delay_minutes: int = 15

    # ── Custom Adapter — Endpoint Şablonları ──────────────────────────────
    # Yalnızca REAL_DATA_PROVIDER=custom iken kullanılır.
    # Şablon değişkenleri: {symbol}, {interval}, {start_date}, {end_date}
    custom_symbols_endpoint: str = "/symbols"
    custom_profile_endpoint: str = "/symbols/{symbol}"
    custom_ohlcv_endpoint: str = "/stocks/{symbol}/ohlcv"
    custom_quote_endpoint: str = "/stocks/{symbol}/quote"
    custom_market_overview_endpoint: str = "/market/overview"
    custom_financials_endpoint: str = "/stocks/{symbol}/financials"
    custom_news_endpoint: str = "/stocks/{symbol}/news"

    # ── Custom Adapter — Auth Header Konfigürasyonu ────────────────────────
    # Öncelik: auth_header > api_key_header > Bearer token (api_key) > Basic Auth
    custom_auth_header_name: str | None = None
    custom_auth_header_value: str | None = None
    custom_api_key_header_name: str | None = None
    custom_api_key_header_value: str | None = None

    # ── Piyasa Saat Dilimi ─────────────────────────────────────────────────
    market_timezone: str = "Europe/Istanbul"

    # ── Cache & Trading ────────────────────────────────────────────────────
    redis_cache_enabled: bool = True
    paper_trading_enabled: bool = True
    paper_commission_rate: float = 0.001
    paper_slippage_rate: float = 0.0005
    max_position_percent: float = 0.20
    max_daily_loss_percent: float = 0.03
    max_open_positions: int = 10
    min_signal_confidence: float = 0.55
    block_high_risk_trades: bool = True
    trading_kill_switch: bool = True

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("data_provider", mode="before")
    @classmethod
    def validate_data_provider(cls, v: str) -> str:
        normalized = str(v).lower().strip()
        if normalized not in VALID_DATA_PROVIDERS:
            import logging
            logging.getLogger("bist-pusula.config").warning(
                "Geçersiz DATA_PROVIDER='%s'. Geçerli değerler: %s. "
                "Uygulama veri sağlayıcısı başlatılamayacak.",
                v,
                ", ".join(sorted(VALID_DATA_PROVIDERS)),
            )
        return normalized

    @field_validator("real_data_provider", mode="before")
    @classmethod
    def validate_real_data_provider(cls, v: str) -> str:
        normalized = str(v).lower().strip()
        if normalized not in VALID_REAL_DATA_PROVIDERS:
            import logging
            logging.getLogger("bist-pusula.config").warning(
                "Bilinmeyen REAL_DATA_PROVIDER='%s'. Desteklenen değerler: %s. "
                "Hata fırlatılacak.",
                v,
                ", ".join(sorted(VALID_REAL_DATA_PROVIDERS)),
            )
        return normalized


    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        is_prod = self.app_env.lower().strip() == "production" or self.environment.lower().strip() == "production"
        
        # 1. JWT_SECRET default olamaz
        if is_prod and self.jwt_secret in {"dev-change-me", "", "change-me", "default_secret_key"}:
            raise ValueError("JWT_SECRET production ortamında güvenli bir değer olmalıdır.")
            
        # 2. DATA_PROVIDER=real ise REAL_DATA_API_BASE_URL boş olamaz
        if is_prod and self.data_provider == "real" and (not self.real_data_api_base_url or not self.real_data_api_base_url.strip()):
            raise ValueError("DATA_PROVIDER=real iken REAL_DATA_API_BASE_URL boş olamaz.")
            
        # 3. CORS wildcard olamaz
        if is_prod:
            allowed = self.cors_allowed_origins.split(",") if self.cors_allowed_origins else []
            if "*" in allowed or self.cors_origins == "*":
                raise ValueError("CORS wildcard (*) production ortamında güvenlik nedeniyle engellenmiştir.")
                
            # 4. TRADING_KILL_SWITCH true kalmalı, Real trading disabled kalmalı
            if not self.trading_kill_switch:
                raise ValueError("Production ortamında TRADING_KILL_SWITCH true olmalıdır.")
            if self.real_trading_enabled:
                raise ValueError("Production ortamında REAL_TRADING_ENABLED false olmalıdır.")
                
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


DISCLAIMER = (
    "Bu çıktı yalnızca eğitim ve bilgilendirme amaçlıdır; "
    "yatırım tavsiyesi değildir."
)
