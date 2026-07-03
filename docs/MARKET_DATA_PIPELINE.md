# Piyasa Verisi Akışı

```text
Frontend
  → FastAPI endpoint
  → MarketDataService
  → Redis / in-memory cache
  → DataProvider
  → AnalysisService
  → IndicatorService
  → SignalEngine
  → standart API cevabı
```

`MarketDataService` sembol, profil, quote, overview ve OHLCV erişimini merkezileştirir. `AnalysisService` indikatör ve sinyal cache'ini yönetir. Signal engine hiçbir provider import etmez.

Veri alımı için `MarketDataIngestionService` provider OHLCV cevabını `DataQualityService` ile denetler ve repository katmanına upsert eder. MySQL kullanılamazsa admin akışları log üreterek geçici bellek repository'sine düşebilir; üretimde bu fallback için alarm kurulmalıdır.

OHLCV tablosunda `(symbol, interval, timestamp)` unique constraint'i duplicate kalıcılığı engeller.

