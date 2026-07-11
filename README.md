# BIST Pusula / bist_bot

Borsa İstanbul için eğitim amaçlı modern analiz, sinyal, backtest ve paper trading uygulaması.

Bu proje yatırım tavsiyesi vermez ve bu sürümde gerçek emir göndermez.

## Paper trading nedir?

Paper trading, gerçek para kullanmadan sanal bakiye ile emir ve pozisyon simülasyonu yapmaktır. Paper hesap sıfır pozisyonla başlar ve kullanıcı işlemleriyle dolar.

## Sanal emir nasıl oluşturulur?

Frontend’de `/paper-trading` ekranından sembol, yön, miktar ve emir tipi seçilir. API tarafında:

- `POST /paper-trading/orders`
- `GET /paper-trading/orders`
- `GET /paper-trading/positions`
- `GET /paper-trading/performance`

Emirler `PaperBroker` ile simüle edilir. MARKET emirler son demo fiyattan, LIMIT/STOP/TAKE_PROFIT emirleri koşula göre `FILLED` veya `PENDING` olur.

## Sinyalden sanal emir

Sinyal kartlarında “Sanal emir oluştur” bağlantısı vardır. Bu akış yalnızca formu sembol ve yön ile doldurur. Kullanıcı miktar ve emir tipini seçip manuel onay vermeden emir oluşturulmaz.

API:

- `POST /paper-trading/orders/from-signal`

## RiskGuard nasıl çalışır?

Her sanal emir öncesi `RiskGuardService` çalışır:

- bakiye kontrolü
- maksimum pozisyon oranı
- maksimum günlük zarar
- maksimum açık pozisyon sayısı
- minimum sinyal güven skoru
- HIGH risk sinyal engeli
- veri kalitesi uyarısı

Varsayılanlar:

- Komisyon: `%0.10`
- Slippage: `%0.05`
- Maksimum pozisyon: `%20`
- Minimum sinyal güveni: `%55`

## Gerçek emir gönderiliyor mu?

Hayır. Gerçek emir gönderimi bu sürümde kapalıdır. `RealBrokerPlaceholder` her denemede şu mesajı döndürür:

```text
Real trading is disabled in this version.
```

Gerçek trade bot bu sürümde yoktur; aracı kurum API bağlantısı, gerçek API key saklama ve canlı emir gönderme yapılmaz.

## Dokümantasyon

- [Paper Trading](docs/PAPER_TRADING.md)
- [Order Execution](docs/ORDER_EXECUTION.md)
- [RiskGuard](docs/RISK_GUARD.md)
- [Trade Journal](docs/TRADE_JOURNAL.md)
- [Portfolio Simulation](docs/PORTFOLIO_SIMULATION.md)
- [Real Trading Safety Requirements](docs/REAL_TRADING_SAFETY_REQUIREMENTS.md)
- [Future Trade Bot Roadmap](docs/FUTURE_TRADE_BOT_ROADMAP.md)

## Yasal uyarı

Analizler, sinyaller, backtest ve paper trading sonuçları yalnızca eğitim ve bilgilendirme amaçlıdır; yatırım tavsiyesi değildir.

## Kullanıcı oluşturma

Hazır demo kullanıcı yüklenmez. İlk kullanıcıyı `/register` ekranından veya `POST /auth/register` endpoint'iyle oluşturun.

Admin hesabı hazır yüklenmez. Admin rolü verilmesi gereken kullanıcıyı ortamınıza uygun yönetim akışıyla oluşturun.

## Register / login nasıl çalışır?

`POST /auth/register` kullanıcı oluşturur, şifre PBKDF2-SHA256 ile hashlenir. `POST /auth/login` access token ve refresh token döndürür. Protected endpointler `Authorization: Bearer <token>` ister.

## Protected route mantığı

Frontend token’ı localStorage’da tutar, API client isteklerde Authorization header ekler. `401` gelirse refresh token ile yenilemeyi dener; başarısızsa logout yapar.

## Environment

`.env.example` dosyasını `.env` olarak kopyalayın ve özellikle `JWT_SECRET` değerini değiştirin. Production ortamında default JWT secret ile uygulama başlamaz.

## Docker

Development:

```bash
docker compose -f docker-compose.dev.yml up --build
```

Production (Nginx üzerinden tek port):

```bash
docker compose -f docker-compose.prod.yml up --build -d
```

Production compose MySQL, Redis, backend, frontend ve Nginx reverse proxy içerir. Frontend API adresi build anında `/api` olur; Nginx bu istekleri backend'e iletir.

## Migration ve seed

```bash
cd apps/api
alembic upgrade head
python -m app.db.bootstrap
```

Bootstrap SQLAlchemy modellerinden şema oluşturur; kullanıcı, portföy, sinyal veya OHLCV demo verisi yüklemez.

## Alarmlar ve bildirimler

Kullanıcılar `/alerts` sayfasından fiyat, RSI, hacim, model sinyali, risk ve destek/direnç bazlı alarm oluşturabilir.

Desteklenen temel alarm tipleri:

- `PRICE_ABOVE`
- `PRICE_BELOW`
- `RSI_ABOVE`
- `RSI_BELOW`
- `VOLUME_SPIKE`
- `SIGNAL_CHANGED`
- `BUY_SIGNAL`
- `SELL_SIGNAL`
- `HIGH_RISK_SIGNAL`
- `SUPPORT_BROKEN`
- `RESISTANCE_BROKEN`

Alarm job manuel çalıştırma:

```bash
POST /alerts/check-now
POST /admin/jobs/check-alerts
```

Bildirimler ilk sürümde uygulama içidir. E-posta ve Telegram kanalları placeholder’dır; gerçek token veya SMTP entegrasyonu yoktur.

Günlük özet preview:

```bash
POST /notifications/daily-summary/preview
```

Bildirimler ve alarmlar yatırım tavsiyesi değildir; hiçbir bildirim “kesin al/sat” dili kullanmaz.

## Gerçek Veri (Real Data) Entegrasyonu

Uygulamada gerçek piyasa verisiyle çalışabilmek için aşağıdaki adımlar takip edilmelidir:

### 1. Gerçek Veriyi Aktif Etme
`.env` dosyasında veri sağlayıcısını real yapın ve sağlayıcı tipini belirleyin:
```ini
DATA_PROVIDER=real
REAL_DATA_PROVIDER=custom # finnet, matriks, foreks, ideal, dxfeed veya custom
```
Eğer `REAL_DATA_PROVIDER=custom` seçilirse, custom API şablonlarını ve mapping ayarlarını yapmalısınız:
```ini
REAL_DATA_API_BASE_URL=https://api.verisaglayiciniz.com/v1
CUSTOM_OHLCV_ENDPOINT=/stocks/{symbol}/ohlcv
CUSTOM_QUOTE_ENDPOINT=/stocks/{symbol}/quote
```

### 2. Kimlik Doğrulama (Auth) Ayarları
Sağlayıcınızın istediği auth header, key veya basic auth bilgilerini `.env` içine girin. Bu ayarlar eksikse sistem mock veriye geri dönmez; yanlış veri göstermemek için veri sağlayıcısı başlatılamaz.
```ini
REAL_DATA_API_KEY=your_secret_api_key
CUSTOM_AUTH_HEADER_NAME=Authorization
CUSTOM_AUTH_HEADER_VALUE=Bearer ${REAL_DATA_API_KEY}
```

### 3. Admin Paneli & Manuel Tetiklemeler
Admin panelinden (`/admin` ekranı) şu işlemleri çalıştırabilirsiniz:
- **Bağlantıyı Test Et:** Sağlayıcı API bağlantısını ping atarak test eder.
- **Sembol Listesini Sync Et:** Aktif BIST hisse sembollerini veritabanı ile senkronize eder.
- **Tarihsel OHLCV Sync:** Belirli veya tüm hisselerin günlük barlarını veritabanına çeker ve upsert eder.
- **Quote Refresh:** Barların ve anlık fiyat tekliflerinin (quote) Redis cache katmanında yenilenmesini sağlar.

### 4. Analiz ve Paper Trading
- **Veri Kalitesi Cezası:** Çekilen verilerde eksiklik varsa, `SignalEngine` model güven skorunu (`confidence`) düşürür ve kritik durumlarda sinyali otomatik olarak `HOLD` yapar.
- **Paper Trading:** Fiyat çözümleme sırasıyla en güncel fiyatları (önce anlık quote, yoksa son günlük kapanış) kullanır. Eğer hiçbir veri yoksa emir doğrudan reddedilir.
- **Look-Ahead Koruması:** Geriye dönük testlerde gelecek barların geçmişe sızması teknik olarak engellenmiştir.
