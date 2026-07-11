# BIST Pusula - Veri Lisanslama ve Yasal Uyarı Notları

Bu belge, Borsa İstanbul (BIST) verilerinin lisanslanması, yasal sorumluluklar ve uygulamanın veri elde etme yöntemleri hakkındaki yasal çerçeveyi açıklar.

---

## ⚖️ Lisanslama ve Sözleşme Şartları

1. **BIST Veri Dağıtım Sözleşmeleri:** Borsa İstanbul verileri telif hakkına ve lisans anlaşmalarına tabidir. Gerçek zamanlı (real-time) veya gecikmeli (delayed) verilerin ticari veya bireysel kullanımı için ilgili veri sağlayıcı (Matriks, Foreks, Finnet vb.) ile kullanıcı arasında doğrudan bir sözleşme bulunmalıdır.
2. **Kullanıcı Sorumluluğu:** BIST Pusula uygulaması, API anahtarı veya kimlik doğrulama verisi sağlamaz. Kullanıcılar kendi adlarına kayıtlı lisanslı API anahtarlarını ve kullanım haklarını sisteme `.env` dosyası aracılığıyla tanımlamakla yükümlüdür.
3. **Delayed (Gecikmeli) Veri:** Varsayılan konfigürasyonda gerçek veri sağlayıcılar 15 dakika gecikmeli (`is_delayed=true`) çalışacak şekilde ayarlanmıştır. Anlık veri yayını için yetkilendirilmiş bir lisansınızın olması ve bunu sağlayıcı ayarlarından konfigüre etmeniz gerekir.

---

## ⛔ İzinsiz Veri Kazıma (Scraping) Yasağı

- Uygulama, Borsa İstanbul web sayfası, TradingView, aracı kurum ekranları veya diğer kamuya açık finans platformlarından **izinsiz veri kazıma (scraping) yapmaz**.
- Tüm veri çekme işlemleri, veri sağlayıcılarının resmi REST API/WebSocket uç noktaları üzerinden ve kullanıcının kendi yetkilendirilmiş kimlik bilgileriyle gerçekleştirilir.

---

## 📢 Yatırım Tavsiyesi Uyarısı (Disclaimer)

> [!WARNING]
> **YATIRIM TAVSİYESİ DEĞİLDİR:** BIST Pusula uygulamasının ürettiği model sinyalleri, indikatörler, geçmiş backtest sonuçları ve paper trading raporları hiçbir şekilde yatırım tavsiyesi niteliği taşımaz. Uygulama yalnızca eğitim ve teknik analiz bilgilendirme amacıyla tasarlanmıştır.
>
> **GEÇMİŞ PERFORMANS GARANTİ ETMEZ:** Algoritmik stratejilerin geçmiş tarihsel veriler üzerindeki başarısı (backtest getiri oranları), gelecekteki finansal performansın veya kazancın bir garantisi değildir. Yatırım kararlarınızı kendi analizleriniz ve lisanslı yatırım danışmanınız doğrultusunda almalısınız.
