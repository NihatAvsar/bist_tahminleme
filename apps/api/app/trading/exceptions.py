class TradingError(Exception):
    """Paper trading alanındaki kontrollü iş hataları."""


class TradingDisabledError(TradingError):
    pass


class OrderRejectedError(TradingError):
    def __init__(self, reason: str, warnings: list[str] | None = None) -> None:
        super().__init__(reason)
        self.reason = reason
        self.warnings = warnings or []


class OrderNotFoundError(TradingError):
    pass


class PositionNotFoundError(TradingError):
    pass
