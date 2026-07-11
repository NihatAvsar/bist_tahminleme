# Security Notes

- Password hash kullanılır.
- JWT secret env’den alınır.
- Auth endpointlerinde basit rate limit vardır.
- CORS originleri env ile sınırlanır.
- Security headers eklenir.
- Gerçek trading kapalıdır.
- `TRADING_KILL_SWITCH=true` varsayılandır.

Bu MVP ödeme, gerçek broker API key saklama veya canlı trade bot içermez.
