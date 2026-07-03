# Mimari

BIST Pusula, `apps/web` Next.js istemcisi ile `apps/api` FastAPI servisinden oluşan bir monorepodur. FastAPI; veri sağlayıcı, analiz servisleri, uygulama servisleri ve kalıcılık katmanlarını birbirinden ayırır.

Akış: `API → MarketDataService → cache → repository/provider → AnalysisService → signal/risk engine → web`. Mock sağlayıcı aynı standart Pydantic sözleşmesini kullanan CSV veya lisanslı external adaptörle değiştirilebilir. MySQL 8.4 kalıcı OHLCV ve sembol deposudur; Redis ortak cache katmanıdır. MySQL veya Redis kullanılamazsa geliştirme ortamı log üreterek provider/process içi cache fallback'iyle çalışmaya devam eder.

Docker başlangıcında `python -m app.db.bootstrap` çalışır. Bu işlem tabloları oluşturur ve eksik demo kullanıcı, sembol, OHLCV, indikatör, sinyal, portföy ve paper hesap kayıtlarını idempotent biçimde yükler. Şema değişiklikleri büyüdüğünde `create_all` yerine Alembic migration zincirine geçilmelidir.

Gerçek işlem mimarisi özellikle API akışının dışındadır. `RealBrokerAdapter` kapalıdır ve emir denemesinde hata verir.
