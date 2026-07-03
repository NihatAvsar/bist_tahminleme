# External Provider Entegrasyonu

Gerekli ayarlar:

```env
DATA_PROVIDER=external
EXTERNAL_API_BASE_URL=https://licensed-provider.example
EXTERNAL_API_KEY=secret
EXTERNAL_API_TIMEOUT=10
EXTERNAL_API_RETRIES=2
```

Adaptör timeout, sınırlı retry, HTTP hata dönüşümü ve 429 rate-limit davranışı için iskelet içerir. Gerçek endpoint eşlemeleri sağlayıcı seçildikten sonra standart Pydantic şemalarına dönüştürülmelidir.

URL veya API key yoksa `External provider is not configured.` loglanır ve uygulama mock provider'a düşer. API anahtarı kaynak koda veya frontend'e yazılmamalıdır.

Üretime geçmeden önce lisans kapsamı, sembol eşlemesi, timezone, kurumsal aksiyon düzeltmeleri, rate limit, veri gecikmesi ve SLA doğrulanmalıdır.
