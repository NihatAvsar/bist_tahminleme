# Cache Stratejisi

| Veri | TTL |
|---|---:|
| Sembol listesi/profili | 1 saat |
| Piyasa görünümü | 60 saniye |
| Son fiyat | 30 saniye |
| Teknik indikatörler | 5 dakika |
| Model sinyali | 5 dakika |

Redis açıksa birincil cache'tir. Bağlantı kurulamazsa uygulama loglayarak process içi TTL cache'e geçer. Cache miss provider'a gider; OHLCV ingestion sonrası ilgili sembolün market ve analiz anahtarları temizlenir.

Process içi cache çok instance'lı üretim dağıtımı için ortak değildir; üretimde Redis ve gözlemlenebilir cache hit/miss metrikleri kullanılmalıdır.

