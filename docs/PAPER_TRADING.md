# Paper Trading

BIST Pusula paper trading modülü gerçek para kullanmadan sanal emir, pozisyon ve performans takibi yapar.

Önemli güvenlik ilkeleri:

- Gerçek emir gönderilmez.
- Aracı kurum API bağlantısı yoktur.
- Sinyalden emir akışı otomatik trade bot değildir; kullanıcı manuel onay verir.
- Tüm kritik işlemler audit log’a yazılır.
- Paper trading sonuçları yatırım tavsiyesi değildir.

## Paper hesap

Paper hesap sıfır pozisyonla başlar. Sanal bakiye ve pozisyonlar kullanıcı emirleriyle güncellenir.

Endpointler:

- `GET /paper-trading/account`
- `POST /paper-trading/account/reset`
- `GET /paper-trading/equity-curve`

## Emir akışı

1. Kullanıcı manuel emir formunu doldurur.
2. `RiskGuardService` emir öncesi kontrol yapar.
3. `PaperBroker` emri `ExecutionEngine` ile simüle eder.
4. Dolan emir pozisyon ve nakit bakiyeyi günceller.
5. Emir, fill, reject, cancel ve pozisyon olayları audit log’a yazılır.

Desteklenen emir tipleri:

- `MARKET`
- `LIMIT`
- `STOP_LOSS`
- `TAKE_PROFIT`

Durumlar:

- `PENDING`
- `FILLED`
- `PARTIALLY_FILLED` için mimari hazırdır
- `CANCELLED`
- `REJECTED`

## Sinyalden sanal emir

`POST /paper-trading/orders/from-signal` sinyali okuyarak önerilen yönü order formuna taşır. Kullanıcı miktarı ve emir tipini seçer; kullanıcı onayı olmadan emir oluşturulmaz.
