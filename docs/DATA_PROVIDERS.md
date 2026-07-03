# Veri Sağlayıcıları

Uygulama veriye yalnızca `DataProvider` arayüzü üzerinden erişir. Frontend, indikatör ve sinyal katmanları seçili provider'ı bilmez.

## Seçim

`.env`:

```env
DATA_PROVIDER=mock
```

Desteklenen değerler:

- `mock`: `data/bist_symbols.csv` kataloğundan 10 sembol yükler ve deterministik OHLCV üretir.
- `csv`: `CSV_DATA_DIR` içindeki `symbols.csv` ve sembol OHLCV dosyalarını okur.
- `external`: lisanslı sağlayıcı için güvenli HTTP adaptör iskeletidir.

`external` eksik URL/API key ile veya `csv` geçersiz dizinle seçilirse uygulama olayı loglar ve `MockDataProvider` ile çalışmaya devam eder.

## Standart sözleşmeler

Provider'lar `SymbolProfile`, `OHLCVResponse`, `LatestQuote`, `MarketOverview`, `Financials` ve `NewsItem` Pydantic şemalarını döndürür. OHLCV cevabı:

```json
{
  "symbol": "THYAO",
  "interval": "1d",
  "data": [{
    "timestamp": "2026-07-03T00:00:00",
    "open": 289.1,
    "high": 293.4,
    "low": 287.8,
    "close": 291.25,
    "volume": 4821000
  }],
  "source": "mock",
  "is_delayed": true,
  "currency": "TRY"
}
```

Mock ve CSV geliştirme/test verisidir. Üretimde Borsa İstanbul verisini kullanma ve dağıtma lisansına sahip sağlayıcı zorunludur.

