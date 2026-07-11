from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas import normalize_symbol

AlertType = Literal[
    "PRICE_ABOVE",
    "PRICE_BELOW",
    "RSI_ABOVE",
    "RSI_BELOW",
    "MACD_BULLISH_CROSS",
    "MACD_BEARISH_CROSS",
    "VOLUME_SPIKE",
    "SIGNAL_CHANGED",
    "BUY_SIGNAL",
    "SELL_SIGNAL",
    "HOLD_SIGNAL",
    "SUPPORT_BROKEN",
    "RESISTANCE_BROKEN",
    "HIGH_RISK_SIGNAL",
    "PORTFOLIO_LOSS_LIMIT",
    "PAPER_POSITION_STOP_AREA",
    "PAPER_POSITION_TARGET_AREA",
]


class AlertCreate(BaseModel):
    symbol: str
    alert_type: AlertType
    threshold_value: float | None = Field(default=None)
    condition: dict[str, Any] = Field(default_factory=dict)
    timeframe: str = Field(default="1d", pattern=r"^[0-9]+[mhdwDWM]$")
    trigger_once: bool = True
    is_active: bool = True

    _symbol = field_validator("symbol")(normalize_symbol)


class AlertUpdate(BaseModel):
    threshold_value: float | None = None
    condition: dict[str, Any] = Field(default_factory=dict)
    timeframe: str = Field(default="1d", pattern=r"^[0-9]+[mhdwDWM]$")
    trigger_once: bool = True
    is_active: bool = True


class NotificationCreate(BaseModel):
    user_id: int
    title: str
    message: str
    type: Literal["ALERT", "SIGNAL", "SYSTEM", "PAPER_TRADING", "BACKTEST", "DATA_PROVIDER"] = "ALERT"
    severity: Literal["INFO", "WARNING", "ERROR", "SUCCESS"] = "INFO"
    related_symbol: str | None = None
    related_alert_id: int | None = None
