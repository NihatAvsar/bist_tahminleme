# Teknik İndikatörler

`app/analysis/indicators.py` şu nedensel hesaplamaları sağlar:

- SMA 20/50/100/200
- EMA 12/26/50/200
- RSI 14
- MACD, signal ve histogram
- Bollinger Bands
- Wilder ATR 14
- Stochastic RSI
- Hacim SMA20 ve hacim oranı
- Momentum 5/10/20
- Rate of Change
- Yıllıklandırılmış volatilite ve 0–100 volatilite skoru
- SMA20/50/100/200 fiyat uzaklıkları
- 5/20/60 günlük getiriler

Yetersiz geçmişte indikatör `null` döner. Hesaplar gelecekteki satırları kullanmaz. Frontend `null` değerini “— / Yetersiz veri” olarak gösterir.

Destek/direnç; local high/low pivotları, hacim ağırlığı, klasik pivot fallback'i ve yakınlık sıralamasıyla en fazla üç destek/direnç üretir.

