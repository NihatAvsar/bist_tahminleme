# Feature Engineering

Feature matrisi her `t` satırında yalnızca `0..t` verisini kullanır:

- `rsi_14`, `macd_histogram`
- SMA20/SMA50 üstü bayrakları ve ortalama sıralaması
- Destek/direnç yakınlığı
- `volume_ratio`, `volatility_score`, `atr_percent`
- 5/20 günlük momentum ve getiri
- SMA20/SMA50 uzaklıkları
- `market_regime_score`

Label feature katmanında üretilmez. ML eğitiminde sonraki beş gün getirisi yalnızca hedef değişken oluşturmak için kullanılır; feature'lara eklenmez.

Regresyon testi, veri sonuna gelecek satırlar eklendiğinde geçmiş feature satırının değişmediğini doğrular.

