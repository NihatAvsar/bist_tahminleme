# Strateji Karşılaştırması

`POST /backtest/compare` aynı veri ve maliyet varsayımlarıyla şu stratejileri karşılaştırır:

- `rule_based`
- `ml_based`
- `hybrid`
- `buy_and_hold`

Karşılaştırma; en yüksek toplam getiri, en düşük drawdown ve en yüksek Sharpe-benzeri oranı ayrı ayrı raporlar. Aynı hibrit sinyal hesapları stratejiler arasında cache edilir; kıyaslar aynı karar zamanlarını kullanır.

“En iyi” sonucu geçmiş döneme özgüdür ve strateji seçme tavsiyesi değildir.

