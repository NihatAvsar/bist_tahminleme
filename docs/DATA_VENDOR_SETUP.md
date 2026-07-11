# BIST Pusula - Veri Sağlayıcı Kurulum Kılavuzu

Bu kılavuz, desteklenen lisanslı veri sağlayıcılarının (vendors) entegrasyonu için gerekli ortam değişkenlerini ve kurulum detaylarını içerir.

---

## 🔌 Desteklenen Sağlayıcılar ve Env Ayarları

Veri sağlayıcınızı aktif etmek için `.env` dosyasındaki `DATA_PROVIDER=real` yaptıktan sonra `REAL_DATA_PROVIDER` değerini aşağıdaki seçeneklerden birine ayarlamanız gerekir.

### 1. Custom API (Özel API Bağlantısı)
Kendi veri dağıtıcınızın REST API uç noktalarını map etmek için kullanılır:
```ini
REAL_DATA_PROVIDER=custom
REAL_DATA_API_BASE_URL=https://api.veridagitici.com/v1
REAL_DATA_API_KEY=your_api_key
REAL_DATA_TIMEOUT_SECONDS=10
```

### 2. Finnet
Finnet web servisleri üzerinden veri almak için:
```ini
REAL_DATA_PROVIDER=finnet
REAL_DATA_API_BASE_URL=https://api.finnet.com.tr
REAL_DATA_USERNAME=finnet_kullanici
REAL_DATA_PASSWORD=finnet_sifre
```

### 3. Matriks
Matriks API Gateway entegrasyonu için:
```ini
REAL_DATA_PROVIDER=matriks
REAL_DATA_API_BASE_URL=http://localhost:8080/matriks-api
REAL_DATA_API_KEY=matriks_token
```

### 4. Foreks
Foreks Mobile/Web API entegrasyonu için:
```ini
REAL_DATA_PROVIDER=foreks
REAL_DATA_API_BASE_URL=https://api.foreks.com
REAL_DATA_API_KEY=foreks_secret_token
```

### 5. dxFeed
dxFeed veri beslemesi (BIST paketi) entegrasyonu için:
```ini
REAL_DATA_PROVIDER=dxfeed
REAL_DATA_API_BASE_URL=https://demo.dxfeed.com/api
REAL_DATA_USERNAME=dxfeed_user
REAL_DATA_PASSWORD=dxfeed_password
```

---

## ⚡ Rate Limit ve Zaman Aşımı Politikası

- **Rate Limit:** `.env` içerisindeki `REAL_DATA_RATE_LIMIT_PER_MINUTE` değeri, sağlayıcıya dakikada gönderilebilecek maksimum istek sayısını sınırlar (varsayılan: 60). Sınır aşıldığında istekler bekletilir veya HTTP 429 döndürülür.
- **Timeout:** API bağlantılarında varsayılan timeout süresi `10` saniyedir. Sağlayıcı yanıt vermezse otomatik olarak retry ve ardından veritabanı/cache fallback devreye girer.
