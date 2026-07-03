# Profesyonel Backtest

Parametreler:

- Sembol ve tarih aralığı
- Başlangıç nakdi
- Komisyon ve slippage
- Stop-loss / take-profit
- Maksimum pozisyon oranı
- `rule_based`, `ml_based`, `hybrid`, `buy_and_hold`
- Timeframe

Motor long-only çalışır. Sinyal `t-1` kapanışına kadar bilinen veriyle üretilir ve emir `t` açılışında gerçekleşir. Alımda pozitif, satımda negatif slippage uygulanır. Komisyon iki yönde hesaplanır.

Sonuçlar toplam getiri, aynı hisse buy-and-hold benchmark, nakit benchmark, maksimum drawdown, win rate, profit factor, Sharpe-benzeri oran, işlem süresi, en iyi/kötü işlem, equity curve ve işlem listesini içerir. BIST 100 verisi yoksa açık not döner.

Geçmiş performans gelecek performansın garantisi değildir.

