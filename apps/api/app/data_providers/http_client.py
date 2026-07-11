"""
http_client.py
==============
Vendor adapter'ları için güvenli merkezi HTTP istemcisi.

Özellikler:
  - Timeout yönetimi
  - Otomatik yeniden deneme (exponential backoff)
  - Rate-limit yönetimi (429)
  - Auth header injection
  - 401/403/429/500 hata yönetimi
  - JSON parse doğrulama
  - Detaylı request/response loglama
  - Temiz exception hiyerarşisi

Kullanım:
    client = VendorHTTPClient(
        base_url="https://api.example.com",
        headers={"Authorization": "Bearer TOKEN"},
        timeout=10,
        max_retries=3,
    )
    data = client.get("/stocks/THYAO/quote")
"""
from __future__ import annotations

import logging
import time
from typing import Any

import httpx

from .exceptions import (
    DataProviderError,
    ProviderAuthError,
    ProviderRateLimitError,
    ProviderTimeoutError,
)

logger = logging.getLogger("bist-pusula.data.http")

# Retry edilebilir HTTP durum kodları
_RETRYABLE_STATUS = {500, 502, 503, 504}
# Varsayılan backoff süresi (saniye) — her denemede 2x artar
_BACKOFF_BASE = 1.0
_BACKOFF_MAX = 8.0


class ProviderResponseError(DataProviderError):
    """Sağlayıcı geçersiz veya beklenmedik bir yanıt döndürdü."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class VendorHTTPClient:
    """
    Lisanslı veri sağlayıcıları için dayanıklı HTTP istemcisi.

    Tüm vendor adapter'lar bu sınıfı kullanmalıdır; doğrudan httpx
    veya requests kullanılmamalıdır.
    """

    def __init__(
        self,
        base_url: str,
        headers: dict[str, str] | None = None,
        timeout: float = 10.0,
        max_retries: int = 3,
        rate_limit_per_minute: int = 60,
        provider_name: str = "unknown",
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.headers: dict[str, str] = {"Accept": "application/json", "Content-Type": "application/json"}
        if headers:
            self.headers.update(headers)
        self.timeout = timeout
        self.max_retries = max_retries
        self.rate_limit_per_minute = rate_limit_per_minute
        self.provider_name = provider_name
        # Rate limit izleyici
        self._request_times: list[float] = []

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        """GET isteği atar, JSON olarak döner."""
        return self._request("GET", path, params=params)

    def post(self, path: str, json: dict[str, Any] | None = None) -> Any:
        """POST isteği atar, JSON olarak döner."""
        return self._request("POST", path, json=json)

    # ------------------------------------------------------------------ #
    # İç işlemler
    # ------------------------------------------------------------------ #

    def _enforce_rate_limit(self) -> None:
        """
        Rate limit aşılıyorsa uyku uygular.
        Dakika başına istek sayısını takip eder.
        """
        now = time.monotonic()
        window = 60.0
        self._request_times = [t for t in self._request_times if now - t < window]
        if len(self._request_times) >= self.rate_limit_per_minute:
            oldest = self._request_times[0]
            wait = window - (now - oldest) + 0.05
            if wait > 0:
                logger.debug(
                    "Rate limit bekleniyor provider=%s wait=%.2fs",
                    self.provider_name,
                    wait,
                )
                time.sleep(wait)
        self._request_times.append(time.monotonic())

    def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> Any:
        url = f"{self.base_url}{path}"
        last_exc: Exception | None = None

        for attempt in range(self.max_retries + 1):
            self._enforce_rate_limit()

            try:
                logger.debug(
                    "HTTP istek provider=%s method=%s url=%s attempt=%d/%d",
                    self.provider_name,
                    method,
                    url,
                    attempt + 1,
                    self.max_retries + 1,
                )

                response = httpx.request(
                    method,
                    url,
                    params=params,
                    json=json,
                    headers=self.headers,
                    timeout=self.timeout,
                    follow_redirects=True,
                )

                logger.debug(
                    "HTTP yanit provider=%s status=%d url=%s",
                    self.provider_name,
                    response.status_code,
                    url,
                )

                # ── Hata durumu yönetimi ──────────────────────────────
                if response.status_code in (401, 403):
                    raise ProviderAuthError(
                        f"{self.provider_name} kimlik doğrulama hatası "
                        f"(HTTP {response.status_code}). "
                        "REAL_DATA_API_KEY veya auth header ayarlarını kontrol edin."
                    )

                if response.status_code == 429:
                    retry_after = float(response.headers.get("Retry-After", 2 ** attempt))
                    wait = min(retry_after, _BACKOFF_MAX)
                    if attempt < self.max_retries:
                        logger.warning(
                            "Rate limit asildi provider=%s retry_after=%.1fs attempt=%d",
                            self.provider_name,
                            wait,
                            attempt + 1,
                        )
                        time.sleep(wait)
                        last_exc = ProviderRateLimitError(
                            f"{self.provider_name} istek limiti aşıldı."
                        )
                        continue
                    raise ProviderRateLimitError(
                        f"{self.provider_name} istek limiti aşıldı ve yeniden deneme tükendi."
                    )

                if response.status_code in _RETRYABLE_STATUS:
                    if attempt < self.max_retries:
                        backoff = min(_BACKOFF_BASE * (2 ** attempt), _BACKOFF_MAX)
                        logger.warning(
                            "Sunucu hatasi provider=%s status=%d backoff=%.1fs attempt=%d",
                            self.provider_name,
                            response.status_code,
                            backoff,
                            attempt + 1,
                        )
                        time.sleep(backoff)
                        last_exc = ProviderResponseError(
                            f"{self.provider_name} sunucu hatası: HTTP {response.status_code}",
                            status_code=response.status_code,
                        )
                        continue
                    raise ProviderResponseError(
                        f"{self.provider_name} sunucu hatası: HTTP {response.status_code}",
                        status_code=response.status_code,
                    )

                if not response.is_success:
                    raise ProviderResponseError(
                        f"{self.provider_name} beklenmedik HTTP durumu: {response.status_code} — {url}",
                        status_code=response.status_code,
                    )

                # ── JSON parse ───────────────────────────────────────
                try:
                    return response.json()
                except Exception as json_exc:
                    raise ProviderResponseError(
                        f"{self.provider_name} JSON parse hatası: {json_exc} — url={url}"
                    ) from json_exc

            except httpx.TimeoutException as exc:
                last_exc = ProviderTimeoutError(
                    f"{self.provider_name} zaman aşımı (timeout={self.timeout}s) — url={url}"
                )
                if attempt < self.max_retries:
                    backoff = min(_BACKOFF_BASE * (2 ** attempt), _BACKOFF_MAX)
                    logger.warning(
                        "Timeout provider=%s backoff=%.1fs attempt=%d url=%s",
                        self.provider_name,
                        backoff,
                        attempt + 1,
                        url,
                    )
                    time.sleep(backoff)
                    continue
                raise last_exc from exc

            except (ProviderAuthError, ProviderRateLimitError, ProviderResponseError):
                raise

            except httpx.HTTPError as exc:
                last_exc = DataProviderError(
                    f"{self.provider_name} HTTP bağlantı hatası: {exc} — url={url}"
                )
                if attempt < self.max_retries:
                    backoff = min(_BACKOFF_BASE * (2 ** attempt), _BACKOFF_MAX)
                    logger.warning(
                        "HTTP hata provider=%s backoff=%.1fs attempt=%d",
                        self.provider_name,
                        backoff,
                        attempt + 1,
                    )
                    time.sleep(backoff)
                    continue
                raise last_exc from exc

        # Tüm denemeler tükendi
        raise last_exc or DataProviderError(f"{self.provider_name} isteği başarısız oldu.")
