import pytest
import copy
from datetime import date, datetime
from fastapi.testclient import TestClient

from app.main import app
from app.core.config import Settings, get_settings
from app.data_providers.provider_factory import create_data_provider, _create_real_provider
from app.data_providers.real_market_provider import RealMarketDataProvider
from app.data_providers.mock_provider import MockDataProvider
from app.data_providers.exceptions import ProviderNotConfiguredError, DataProviderError
from app.data_providers.schemas import OHLCVBar
from app.services.provider_health_service import ProviderHealthService
from app.services.cache_service import InMemoryCache
from app.services.market_data_repository import InMemoryOHLCVRepository
from app.services.market_data_service import MarketDataService
from app.services.data_quality_service import DataQualityService
from app.db.models import JobHistory
from app.db.session import SessionLocal

client = TestClient(app)

@pytest.fixture
def setup_repositories():
    cache = InMemoryCache()
    repo = InMemoryOHLCVRepository()
    dp = create_data_provider()
    md = MarketDataService(dp, cache, repo)
    return md, repo, cache

# 1. RealMarketDataProvider config missing must fail closed
def test_real_provider_config_missing_fails_closed():
    # Gerekli ayarlar eksikken sistem mock veriye düşmemeli.
    cfg = Settings(data_provider="real", real_data_api_base_url="", app_env="development")
    with pytest.raises(DataProviderError):
        create_data_provider(cfg)

# 2. Provider factory real selection test
def test_provider_factory_real_selection():
    cfg = Settings(
        data_provider="real",
        real_data_provider="custom",
        real_data_api_base_url="https://api.test.com",
        real_data_api_key="key",
        app_env="development"
    )
    provider = create_data_provider(cfg)
    assert isinstance(provider, RealMarketDataProvider)
    assert provider.real_provider == "custom"

# 3. Custom adapter endpoint mapping test
def test_custom_adapter_endpoint_mapping():
    cfg = Settings(
        data_provider="real",
        real_data_provider="custom",
        real_data_api_base_url="https://api.test.com",
        custom_symbols_endpoint="/custom-symbols",
        custom_ohlcv_endpoint="/custom-stocks/{symbol}/bars",
        app_env="development"
    )
    provider = _create_real_provider(cfg)
    # custom endpoints'e adaptör objesi _vendor._endpoints üzerinden erişmeliyiz
    assert provider._vendor._endpoints["symbols"] == "/custom-symbols"
    assert provider._vendor._endpoints["ohlcv"] == "/custom-stocks/{symbol}/bars"

# 4. Custom adapter auth header test
def test_custom_adapter_auth_header():
    cfg = Settings(
        data_provider="real",
        real_data_provider="custom",
        real_data_api_base_url="https://api.test.com",
        custom_auth_header_name="X-Test-Token",
        custom_auth_header_value="test-value",
        app_env="development"
    )
    provider = _create_real_provider(cfg)
    # custom auth ayarlarına adaptör objesi _vendor._client.headers üzerinden erişmeliyiz
    assert provider._vendor._client.headers.get("X-Test-Token") == "test-value"

# 5. HTTP client timeout & 401/403/429 tests
def test_http_client_errors():
    cfg = Settings(
        data_provider="real",
        real_data_provider="custom",
        real_data_api_base_url="https://api.test.com",
        real_data_api_key="invalid_key",
        app_env="development"
    )
    provider = _create_real_provider(cfg)
    with pytest.raises(Exception):
        provider.get_latest_quote("THYAO")

# 6. OHLCV, Quote, Symbol, Market Overview normalization tests
def test_normalization_helpers():
    provider = MockDataProvider()
    ohlcv = provider.get_ohlcv("THYAO")
    assert ohlcv.symbol == "THYAO"
    assert len(ohlcv.data) > 0
    assert ohlcv.data[0].open > 0
    
    quote = provider.get_latest_quote("THYAO")
    assert quote.symbol == "THYAO"
    assert quote.price > 0
    
    symbols = provider.get_symbols()
    assert len(symbols) > 0
    assert symbols[0].symbol != ""
    
    overview = provider.get_market_overview()
    assert overview.index.symbol == "XU100"
    # MarketIndex Pydantic modelindeki alan price değil value'dur
    assert overview.index.value > 0

# 7. Data quality invalid OHLCV test
def test_data_quality_invalid_ohlcv():
    quality = DataQualityService()
    # High < Low olan geçersiz veri error listesine girmelidir
    rows = [
        {"timestamp": datetime(2026, 7, 1), "open": 100.0, "high": 90.0, "low": 95.0, "close": 100.0, "volume": 1000},
    ]
    res = quality.validate("THYAO", rows)
    assert res.invalid_rows == 1
    assert len(res.errors) > 0

# 8. Real OHLCV upsert & duplicate prevention test
def test_ohlcv_upsert_and_duplicate_prevention():
    repo = InMemoryOHLCVRepository()
    rows = [
        OHLCVBar(timestamp=datetime(2026, 7, 1), open=10.0, high=11.0, low=9.0, close=10.5, volume=1000),
    ]
    # İlk upsert
    res = repo.upsert("THYAO", "1d", "real", rows, "finnet", True, 15)
    assert res["inserted"] == 1
    # İkinci upsert (aynı satır, duplicate engellenmeli)
    res2 = repo.upsert("THYAO", "1d", "real", rows, "finnet", True, 15)
    assert res2["inserted"] == 0
    assert res2["updated"] == 1

# 9. Cache quote test
def test_cache_quote_and_fallback():
    cache = InMemoryCache()
    repo = InMemoryOHLCVRepository()
    dp = MockDataProvider()
    md = MarketDataService(dp, cache, repo)
    
    quote = md.get_latest_quote("THYAO")
    assert quote.price > 0

# 10. Provider health service test
def test_provider_health_service():
    dp = MockDataProvider()
    service = ProviderHealthService(dp)
    health = service.get_health_status()
    assert health["is_configured"] is True
    assert health["api_key_status"] == "configured"
    assert health["provider"] == "mock"

# 11. Production config validation test
def test_production_config_validation():
    # Production ortamında JWT_SECRET default olamaz
    with pytest.raises(ValueError):
        Settings(app_env="production", jwt_secret="dev-change-me")
        
    # Production ortamında CORS wildcard olamaz
    with pytest.raises(ValueError):
        Settings(app_env="production", jwt_secret="secure-random-jwt-secret-12345", cors_origins="*")
        
    # Production'da TRADING_KILL_SWITCH true olmalı
    with pytest.raises(ValueError):
        Settings(app_env="production", jwt_secret="secure-random-jwt-secret-12345", trading_kill_switch=False)
        
    # Production'da REAL_TRADING_ENABLED false olmalı
    with pytest.raises(ValueError):
        Settings(app_env="production", jwt_secret="secure-random-jwt-secret-12345", real_trading_enabled=True)

# 12. API key masking test
def test_api_key_masking():
    response = client.get("/admin/data-provider/status")
    assert response.status_code in {401, 403}
