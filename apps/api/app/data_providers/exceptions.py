class DataProviderError(RuntimeError):
    """Veri sağlayıcı katmanının temel hatası."""


class ProviderNotConfiguredError(DataProviderError):
    """Provider için zorunlu ayarlar eksik."""


class SymbolNotFoundError(DataProviderError):
    """İstenen sembol sağlayıcıda bulunamadı."""


class DataValidationError(DataProviderError):
    """Sağlayıcı verisi standart şemayı karşılamıyor."""


class ProviderRateLimitError(DataProviderError):
    """Harici sağlayıcı istek limitini aştı."""


class ProviderTimeoutError(DataProviderError):
    """Sağlayıcı isteği zaman aşımına uğradı."""


class ProviderAuthError(DataProviderError):
    """Sağlayıcı kimlik doğrulama hatası (geçersiz API anahtarı/şifre)."""


class AdapterNotImplementedError(DataProviderError):
    """
    Gerçek veri adapter'ı henüz implemente edilmedi.

    FAZ 2+ : Belirli bir REAL_DATA_PROVIDER için adapter yazılana kadar
             factory bu hatayı alır ve MockDataProvider'a fallback yapar.
    """
