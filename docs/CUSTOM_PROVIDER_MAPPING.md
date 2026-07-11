# BIST Pusula - Custom API Endpoint Eşleme Kılavuzu

Bu kılavuz, `REAL_DATA_PROVIDER=custom` ayarı kullanıldığında veri dağıtıcınızın REST API yanıtlarını uygulamanın standart veri tiplerine nasıl haritalayacağınızı (mapping) açıklar.

---

## 🗺️ Endpoint Şablonları

Sistem `.env` üzerinden özelleştirilebilir endpoint şablonları sunar. İstek gönderilirken parantez içindeki değişkenler (`{symbol}`, `{interval}` vb.) otomatik olarak doldurulur:

- `CUSTOM_SYMBOLS_ENDPOINT` (Varsayılan: `/symbols`): Sembol kataloğunu döner.
- `CUSTOM_OHLCV_ENDPOINT` (Varsayılan: `/stocks/{symbol}/ohlcv`): Tarihsel barları döner.
- `CUSTOM_QUOTE_ENDPOINT` (Varsayılan: `/stocks/{symbol}/quote`): Anlık fiyatı döner.
- `CUSTOM_MARKET_OVERVIEW_ENDPOINT` (Varsayılan: `/market/overview`): BIST 100 endeks durumunu döner.

---

## 📊 Yanıt Formatları ve Normalizasyon

Custom adaptör, dış API'den gelen farklı JSON yapılarını uygulamanın standardına dönüştürmek için tasarlanmıştır.

### Örnek OHLCV Yanıt Eşlemesi:
Dış API yanıtı:
```json
[
  {
    "date": "2026-07-09T10:00:00Z",
    "open_price": 290.5,
    "high_price": 295.0,
    "low_price": 289.0,
    "close_price": 292.2,
    "volume_qty": 1500000
  }
]
```
Sistem bu alanları `time`/`timestamp`, `open`, `high`, `low`, `close`, `volume` şeklinde otomatik olarak normalize eder.

### Örnek Quote Yanıt Eşlemesi:
Dış API yanıtı:
```json
{
  "ticker": "THYAO",
  "last_trade_price": 292.2,
  "volume_total": 52000000,
  "last_update": "2026-07-09T15:15:00Z"
}
```
Standart `QuoteResponse` modeline normalize edilerek `price=292.2`, `volume=52000000`, `timestamp=last_update` şeklinde eşleştirilir.
Eğer harici API farklı auth mekanizmaları kullanıyorsa, `CUSTOM_AUTH_HEADER_NAME` ve `CUSTOM_AUTH_HEADER_VALUE` yardımıyla özel yetkilendirme token'ları HTTP header olarak eklenebilir.
