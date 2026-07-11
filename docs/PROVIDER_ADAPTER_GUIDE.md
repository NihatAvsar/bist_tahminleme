# BIST Pusula - Sağlayıcı Adaptörü Geliştirici Kılavuzu

Bu kılavuz, BIST Pusula altyapısına yeni bir veri sağlayıcı vendor adaptörü (`BaseVendorAdapter` türevi) eklemek isteyen geliştiriciler için yazılmıştır.

---

## 🛠️ Adaptör Implementasyonu

Her yeni veri sağlayıcı adaptörü [base_vendor.py](file:///c:/Users/muh_n/Desktop/bist_bot/apps/api/app/data_providers/vendors/base_vendor.py) dosyasında tanımlı `BaseVendorAdapter` soyut sınıfından miras almalı ve aşağıdaki metotları ezmelidir:

```python
from typing import Any
from datetime import date
from app.data_providers.vendors.base_vendor import BaseVendorAdapter
from app.data_providers.base import OHLCVResponse, QuoteResponse, MarketOverviewResponse

class MyNewVendorAdapter(BaseVendorAdapter):
    def get_symbols(self) -> list[dict[str, Any]]:
        # Sağlayıcıdan sembol listesini çeker ve normalize eder
        pass

    def get_ohlcv(
        self, 
        symbol: str, 
        interval: str, 
        start_date: date | None = None, 
        end_date: date | None = None
    ) -> OHLCVResponse:
        # Sağlayıcıdan bar verilerini çeker ve standart OHLCVResponse'a dönüştürür
        pass

    def get_latest_quote(self, symbol: str) -> QuoteResponse:
        # Sağlayıcıdan anlık quote fiyatını sorgular
        pass

    def get_market_overview(self) -> MarketOverviewResponse:
        # Piyasa genel bakış bilgilerini (BIST 100 endeksi vb.) çeker
        pass

    def test_connection(self) -> dict[str, Any]:
        # Bağlantı durumunu doğrulamak için ping/health endpoint'i çağırır
        pass
```

---

## 🔌 Factory Kaydı

Yeni adaptörünüzü oluşturduktan sonra, onu [provider_factory.py](file:///c:/Users/muh_n/Desktop/bist_bot/apps/api/app/data_providers/provider_factory.py) içerisine ve `VALID_REAL_DATA_PROVIDERS` kümesine eklemeniz gerekir:

```python
# app/core/config.py
VALID_REAL_DATA_PROVIDERS = frozenset(
    {"finnet", "matriks", "foreks", "ideal", "dxfeed", "custom", "mynewvendor"}
)
```
Ardından `_create_real_provider` metoduna adaptörün eşlemesini ekleyebilirsiniz.
Adaptörün HTTP istekleri için `BaseVendorAdapter` bünyesindeki retry, timeout ve auth yeteneklerinden faydalanması tavsiye edilir.
