# Veri Kalitesi

`DataQualityService` şu kontrolleri yapar:

- Timestamp ve OHLCV alanlarının varlığı
- Pozitif fiyatlar
- `high >= low` ve OHLC aralık tutarlılığı
- Negatif olmayan hacim
- Aynı timestamp için duplicate
- Ardışık kapanışta %30 üzeri sıçrama uyarısı
- Hafta içi eksik işlem günü uyarısı

Geçersiz satırlar ingestion'a verilmez. Sonuç `checked_rows`, `valid_rows`, `invalid_rows`, `warnings` ve `errors` alanlarını içerir. Uyarılar satırı reddetmez; hatalar reddeder.

