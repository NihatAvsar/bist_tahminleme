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

