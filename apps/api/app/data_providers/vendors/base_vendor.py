"""
base_vendor.py
==============
Tüm vendor adapter'larının uygulaması gereken temel sözleşme.

Her yeni veri sağlayıcısı (Finnet, Matriks, Custom vb.)
bu sınıfı miras almalı ve tüm abstract metotları uygulamalıdır.

Metot isimleri bilinçli olarak `fetch_*` önekiyle başlar (BaseRealProviderAdapter'daki
`get_*`'den ayrımak için); bu sayede hangi katmanda çalıştığınız her zaman açıktır.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import Any


class BaseVendorAdapter(ABC):
    """
    Lisanslı veri sağlayıcısı adapter sözleşmesi.

    Alt sınıflar:
      - CustomAdapter   → esnek env tabanlı HTTP adapter
      - FinnetAdapter   → Finnet veri hizmeti
      - MatriksAdapter  → Matriks Bilgi Dağıtım Hizmetleri
      - ForeksAdapter   → Foreks Bilgi İletişim Hizmetleri
      - IdealAdapter    → İdeal Borsa veri terminali
      - DxFeedAdapter   → dxFeed piyasa veri platformu
    """

    #: Adapter kimliği — log ve status için kullanılır
    adapter_name: str = "base"

    @abstractmethod
    def fetch_symbols(self) -> list[dict[str, Any]]:
        """
        Desteklenen sembol listesini ham dict listesi olarak döndürür.
        Normalizer bu listeyi SymbolProfile listesine dönüştürür.
        """
        ...

    @abstractmethod
    def fetch_symbol_profile(self, symbol: str) -> dict[str, Any]:
        """
        Tek sembol profil verisini ham dict olarak döndürür.
        """
        ...

    @abstractmethod
    def fetch_ohlcv(
        self,
        symbol: str,
        interval: str,
        start_date: date | None,
        end_date: date | None,
    ) -> list[dict[str, Any]] | dict[str, Any]:
        """
        OHLCV bar verisini ham dict listesi veya wrapper dict olarak döndürür.
        Normalizer standart OHLCVBar listesine dönüştürür.
        """
        ...

    @abstractmethod
    def fetch_latest_quote(self, symbol: str) -> dict[str, Any]:
        """
        Anlık fiyat verisini ham dict olarak döndürür.
        """
        ...

    @abstractmethod
    def fetch_market_overview(self) -> dict[str, Any]:
        """
        Piyasa genel görünümünü ham dict olarak döndürür.
        """
        ...

    @abstractmethod
    def fetch_financials(self, symbol: str) -> dict[str, Any]:
        """
        Finansal metrikleri ham dict olarak döndürür.
        """
        ...

    @abstractmethod
    def fetch_news(self, symbol: str) -> list[dict[str, Any]] | dict[str, Any]:
        """
        Haberleri ham dict listesi veya wrapper dict olarak döndürür.
        """
        ...

    def health_check(self) -> dict[str, Any]:
        """
        Sağlayıcı bağlantısını test eder.
        Varsayılan implementasyon fetch_symbols() çağırır.
        Alt sınıflar kendi health endpoint'lerini uygulayabilir.
        """
        try:
            symbols = self.fetch_symbols()
            return {
                "healthy": True,
                "adapter": self.adapter_name,
                "symbols_count": len(symbols) if isinstance(symbols, list) else 0,
                "message": "Bağlantı başarılı.",
            }
        except Exception as exc:
            return {
                "healthy": False,
                "adapter": self.adapter_name,
                "message": str(exc),
            }
