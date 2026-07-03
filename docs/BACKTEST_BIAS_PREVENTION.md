# Backtest Bias Önleme

- Karar fonksiyonuna mevcut işlem barı veya gelecekteki bar verilmez.
- Feature ve indikatörler rolling/recursive olarak yalnızca geçmişten hesaplanır.
- İşlem sinyal barının kapanışında değil sonraki barın açılışında yapılır.
- Komisyon ve slippage sıfır varsayılmaz.
- Aynı barda stop ve take-profit birlikte görülürse muhafazakâr olarak stop seçilir.
- Backtest kaydedilmiş, gelecekte eğitilmiş ML artifact'i kullanmaz.
- Zaman bazlı ML ayrımı kullanılır; random split yoktur.

Kalan riskler: survivorship bias, kurumsal aksiyon düzeltmeleri, gerçek spread/likidite, vergi ve endeks bileşen değişimleri. Üretim öncesinde walk-forward ve out-of-sample dönemler eklenmelidir.

