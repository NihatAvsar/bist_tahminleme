# BIST Pusula - Gerçek Veri Entegrasyonu

Bu kılavuz, Borsa İstanbul (BIST) Pusula uygulamasında gerçek zamanlı ve tarihsel verilerin sisteme nasıl entegre edildiğini, veri akış şemalarını ve mimarisini açıklamaktadır.

---

## 🏗️ Genel Mimari ve Veri Akışı

Uygulamada veri sağlayıcı entegrasyonu temiz bir soyutlama tabakası (`DataProvider` interface'i) üzerine kurulmuştur. Bu sayede uygulamanın analiz motoru (SignalEngine), geriye dönük test (BacktestEngine) ve sanal işlem (PaperBroker) modülleri hangi sağlayıcının kullanıldığından bağımsız olarak çalışır.

```
                    ┌────────────────────────┐
                    │      Frontend UI       │
                    └───────────┬────────────┘
                                │ HTTP API
                                ▼
                    ┌────────────────────────┐
                    │      FastAPI App       │
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │   MarketDataService    │
                    └───────────┬────────────┘
                                │
         ┌──────────────────────┼──────────────────────┐
         ▼                      ▼                      ▼
┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
│   Redis Cache    │  │   MySQL DB       │  │   DataProvider   │
│  (Latest Quote)  │  │  (OHLCV prices)  │  │   (Real/Mock)    │
└──────────────────┘  └──────────────────┘  └──────────────────┘
```

---

## ⚡ Veri Öncelik Sıralaması (Data Precedence)

Sistem bir sembol için fiyat veya bar talebinde bulunduğunda, MarketDataService şu hiyerarşiyle veriyi çözümler:
1. **Redis Cache:** En hızlı erişim için anlık quote (fiyat teklifi) ve market overview verileri Redis üzerinde saklanır.
2. **MySQL Database:** Tarihsel OHLCV bar verileri doğrudan veritabanından çekilir.
3. **Provider API (Matriks, Foreks, Finnet veya Custom):** Veritabanında veya cache'te olmayan eksik veriler sağlayıcı API'sinden çekilir, veri kalitesi kontrolünden geçirildikten sonra veritabanına/cache'e kaydedilir.
4. **Mock Fallback (Sadece Geliştirme/Test):** Eğer gerçek veri sağlayıcı konfigüre edilmemişse veya API hatası alınırsa, sistem güvenli şekilde mock veriye döner.

---

## 🔒 Güvenlik ve Hata Toleransı

- **Maskeleme:** Tüm API anahtarları, şifreler ve kimlik doğrulama başlıkları loglarda otomatik olarak maskelenir. Admin panelde asla açık metin olarak gösterilmez.
- **Resiliency:** MySQL veya sağlayıcı API'sine erişilemediği durumlarda, sistem bellek içi (InMemory) veritabanına ve Redis cache fallback moduna şeffaf bir şekilde geçer.
- **Production Guard:** Canlı (production) ortamda varsayılan JWT_SECRET kullanımı yasaklanmıştır ve gerçek emir iletimini engelleyen trading kill switch'ler aktif kalacak şekilde zorlanmıştır.
