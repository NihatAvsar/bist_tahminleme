from abc import ABC, abstractmethod
from typing import Any


class BrokerAdapter(ABC):
    @abstractmethod
    def submit_order(self, order: dict[str, Any]) -> dict[str, Any]: ...


class RealBrokerAdapter(BrokerAdapter):
    """Güvenlik gereği kapalı gerçek broker yer tutucusu."""

    def submit_order(self, order: dict[str, Any]) -> dict[str, Any]:
        raise PermissionError("Gerçek işlem devre dışı. Açık onay, API anahtarı ve risk kontrolü gerekir.")


class OrderService: ...
class PositionService: ...
class RiskGuardService: ...
class ExecutionEngine: ...

