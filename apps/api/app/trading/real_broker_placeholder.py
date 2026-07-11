from __future__ import annotations

from typing import Any

from app.core.config import get_settings
from app.trading.broker_base import BrokerBase
from app.trading.exceptions import TradingDisabledError
from app.trading.schemas import PaperOrderRequest


class RealBrokerPlaceholder(BrokerBase):
    """
    Gerçek emir gönderme bu sürümde desteklenmez.

    Bu sınıf bilinçli olarak hiçbir aracı kurum API'sine bağlanmaz. Gelecekteki
    entegrasyonlar için interface'i korur, fakat her emir denemesinde hata üretir.
    """

    disabled_message = "Real trading is disabled in this version."

    def _disabled(self) -> None:
        settings = get_settings()
        if settings.trading_kill_switch or not settings.real_trading_enabled:
            raise TradingDisabledError(self.disabled_message)
        raise TradingDisabledError(self.disabled_message)

    def get_account(self) -> dict[str, Any]:
        self._disabled()

    def get_positions(self) -> list[dict[str, Any]]:
        self._disabled()

    def get_orders(self) -> list[dict[str, Any]]:
        self._disabled()

    def place_order(self, order_request: PaperOrderRequest | dict[str, Any]) -> dict[str, Any]:
        self._disabled()

    def cancel_order(self, order_id: int) -> dict[str, Any]:
        self._disabled()

    def get_order_status(self, order_id: int) -> dict[str, Any]:
        self._disabled()
