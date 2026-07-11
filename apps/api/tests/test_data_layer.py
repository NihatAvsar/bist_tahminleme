from datetime import date, datetime, timedelta

import pytest

from app.core.config import Settings
from app.data_providers.csv_provider import CSVDataProvider
from app.data_providers.exceptions import DataProviderError
from app.data_providers.mock_provider import MockDataProvider
from app.data_providers.provider_factory import create_data_provider
from app.services.analysis_service import AnalysisService
from app.services.cache_service import InMemoryCache
from app.services.csv_import_service import CSVImportService
from app.services.data_quality_service import DataQualityService
from app.services.market_data_ingestion_service import MarketDataIngestionService
from app.services.market_data_repository import InMemoryOHLCVRepository
from app.services.market_data_service import MarketDataService


def test_mock_provider_symbols_follow_standard_schema() -> None:
    provider = MockDataProvider()
    symbols = provider.get_symbols()
    assert len(symbols) == 10
    assert symbols[0].market == "BIST"
    assert symbols[0].currency == "TRY"
    assert all(item.is_active for item in symbols)


def test_mock_provider_ohlcv_has_metadata_and_valid_rows() -> None:
    response = MockDataProvider().get_ohlcv("THYAO")
    assert response.symbol == "THYAO"
    assert response.interval == "1d"
    assert response.source == "mock"
    assert response.is_delayed is True
    assert len(response.data) >= 250
    assert all(row.high >= row.low and row.close > 0 and row.volume >= 0 for row in response.data)


def test_provider_factory_rejects_non_real_provider() -> None:
    settings = Settings(
        data_provider="external",
        external_api_base_url=None,
        external_api_key=None,
        redis_cache_enabled=False,
    )
    with pytest.raises(DataProviderError):
        create_data_provider(settings)


def test_data_quality_reports_invalid_duplicate_and_jump() -> None:
    service = DataQualityService()
    rows = [
        {"timestamp": "2025-01-02", "open": 100, "high": 103, "low": 99, "close": 102, "volume": 1000},
        {"timestamp": "2025-01-03", "open": 102, "high": 160, "low": 101, "close": 155, "volume": 1200},
        {"timestamp": "2025-01-03", "open": 155, "high": 156, "low": 154, "close": 155, "volume": 1000},
        {"timestamp": "2025-01-06", "open": 10, "high": 11, "low": 9, "close": 0, "volume": -5},
    ]
    result = service.validate("THYAO", rows)
    assert result.checked_rows == 4
    assert result.valid_rows == 2
    assert result.invalid_rows == 2
    assert any("duplicate" in error for error in result.errors)
    assert any("olağandışı" in warning for warning in result.warnings)


def test_csv_import_validates_and_upserts_duplicates() -> None:
    repository = InMemoryOHLCVRepository()
    provider = MockDataProvider()
    ingestion = MarketDataIngestionService(provider, repository, DataQualityService())
    importer = CSVImportService(ingestion)
    content = (
        "symbol,timestamp,open,high,low,close,volume\n"
        "THYAO,2025-01-02,100.5,103.2,99.8,102.4,12500000\n"
        "THYAO,2025-01-03,102.4,104.0,101.5,103.1,13000000\n"
        "THYAO,2025-01-04,103.1,104.0,102.0,0,-1\n"
    )
    first = importer.import_text(content)
    second = importer.import_text(content)
    assert first["successful_rows"] == 2
    assert first["failed_rows"] == 1
    assert first["inserted"] == 2
    assert second["updated"] == 2
    assert repository.count("THYAO", "1d") == 2


def test_market_data_service_uses_quote_cache() -> None:
    provider = MockDataProvider()
    original = provider.get_ohlcv
    calls = {"count": 0}

    def counted(symbol: str, interval: str = "1d", start_date=None, end_date=None):
        calls["count"] += 1
        return original(symbol, interval, start_date, end_date)

    provider.get_ohlcv = counted  # type: ignore[method-assign]
    service = MarketDataService(provider, InMemoryCache())
    first = service.get_latest_quote("THYAO")
    second = service.get_latest_quote("THYAO")
    assert first == second
    assert calls["count"] == 1


def test_force_refresh_bypasses_quote_cache() -> None:
    provider = MockDataProvider()
    original = provider.get_latest_quote
    calls = {"count": 0}

    def counted(symbol: str):
        calls["count"] += 1
        return original(symbol)

    provider.get_latest_quote = counted  # type: ignore[method-assign]
    service = MarketDataService(provider, InMemoryCache())

    service.get_latest_quote("THYAO")
    service.get_latest_quote("THYAO")
    service.get_latest_quote("THYAO", force_refresh=True)

    assert calls["count"] == 2


def test_signal_engine_is_provider_independent_with_csv(tmp_path) -> None:
    (tmp_path / "symbols.csv").write_text(
        "symbol,name,market,sector,currency,is_active\n"
        "THYAO,Türk Hava Yolları,BIST,Ulaştırma,TRY,true\n",
        encoding="utf-8",
    )
    start = date(2025, 1, 1)
    lines = ["symbol,timestamp,open,high,low,close,volume"]
    for index in range(240):
        current = 100 + index * 0.2
        lines.append(
            f"THYAO,{(start + timedelta(days=index)).isoformat()},{current:.2f},"
            f"{current + 2:.2f},{current - 1:.2f},{current + 1:.2f},{1_000_000 + index * 1000}"
        )
    (tmp_path / "THYAO.csv").write_text("\n".join(lines), encoding="utf-8")

    provider = CSVDataProvider(tmp_path)
    cache = InMemoryCache()
    market_data = MarketDataService(provider, cache)
    signal = AnalysisService(market_data, cache).get_signal("THYAO")

    assert signal["symbol"] == "THYAO"
    assert signal["signal"] in {"BUY", "SELL", "HOLD"}
    assert signal["reasons"]
    assert "yatırım tavsiyesi değildir" in signal["disclaimer"]


def test_in_memory_repository_enforces_upsert_key() -> None:
    repository = InMemoryOHLCVRepository()
    row = MockDataProvider().get_ohlcv("THYAO").data[-1]
    first = repository.upsert("THYAO", "1d", "mock", [row])
    changed = row.model_copy(update={"close": row.close + 1})
    second = repository.upsert("THYAO", "1d", "mock", [changed])
    assert first == {"inserted": 1, "updated": 0}
    assert second == {"inserted": 0, "updated": 1}
    assert repository.count("THYAO", "1d") == 1


def test_partial_repository_data_merges_without_hiding_provider_history() -> None:
    provider = MockDataProvider()
    repository = InMemoryOHLCVRepository()
    imported = provider.get_ohlcv("THYAO").data[10].model_copy(update={"close": 999.0, "high": 1000.0})
    repository.upsert("THYAO", "1d", "csv-import", [imported])
    service = MarketDataService(provider, InMemoryCache(), repository)

    response = service.get_ohlcv("THYAO")
    matching = next(row for row in response.data if row.timestamp == imported.timestamp)
    assert len(response.data) >= 250
    assert matching.close == 999.0
    assert response.source == "mixed"
