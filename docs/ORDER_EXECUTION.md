# Order Execution

Bu sürümde execution yalnızca paper trading içindir.

## Market emir

- Son demo fiyat üzerinden doldurulur.
- Alışta slippage fiyatı yukarı taşır.
- Satışta slippage fiyatı aşağı taşır.
- Komisyon işlem tutarından hesaplanır.

## Limit emir

- BUY limit: güncel fiyat limit fiyata eşit veya altındaysa dolar.
- SELL limit: güncel fiyat limit fiyata eşit veya üstündeyse dolar.
- Koşul sağlanmazsa emir `PENDING` kalır.

## Stop-loss ve take-profit

Basit simülasyon kullanılır. İleride scheduled job pending emirleri periyodik kontrol edebilir.

## PnL

- Alış komisyonu pozisyon maliyetine eklenir.
- Satış komisyonu net gelirden düşer.
- Realized PnL: `(satış fiyatı - ortalama maliyet) * lot - komisyon`
- Unrealized PnL: `(güncel fiyat - ortalama maliyet) * açık lot`
