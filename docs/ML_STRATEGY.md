# ML Strategy

Desteklenen modeller:

- Logistic Regression
- Random Forest
- Gradient Boosting

Hedef, sonraki beş işlem günü getirisine göre `BUY (+1)`, `HOLD (0)`, `SELL (-1)` sınıfıdır. Varsayılan eşikler ±%1,5'tir.

Train/test ayrımı kronolojiktir: ilk %80 eğitim, son %20 test. Random split kullanılmaz. Model artifact'i feature şeması, sürüm ve değerlendirme metrikleriyle `apps/api/models/` altına kaydedilir.

Model dosyası yokken uygulama çökmez; aynı feature'ları kullanan deterministik, açıklanabilir baseline skor çalışır. Backtest kaydedilmiş ve gelecekte eğitilmiş model kullanmaz; leakage-safe baseline kullanır. İleride walk-forward yeniden eğitim eklenmelidir.

