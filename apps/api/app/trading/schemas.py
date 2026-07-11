from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas import normalize_symbol

OrderSide = Literal["BUY", "SELL"]
OrderType = Literal["MARKET", "LIMIT", "STOP_LOSS", "TAKE_PROFIT"]
OrderStatus = Literal["PENDING", "FILLED", "PARTIALLY_FILLED", "CANCELLED", "REJECTED"]


class RiskCheckResult(BaseModel):
    allowed: bool
    reason: str | None = None
    warnings: list[str] = Field(default_factory=list)


class PaperOrderRequest(BaseModel):
    symbol: str
    side: OrderSide
    quantity: int = Field(gt=0, le=1_000_000)
    order_type: OrderType = "MARKET"
    price: float | None = Field(default=None, gt=0)
    stop_price: float | None = Field(default=None, gt=0)
    limit_price: float | None = Field(default=None, gt=0)
    signal_confidence: float | None = Field(default=None, ge=0, le=1)
    signal_risk: Literal["LOW", "MEDIUM", "HIGH"] | None = None
    data_quality_score: float | None = Field(default=None, ge=0, le=1)
    note: str | None = Field(default=None, max_length=500)

    _symbol = field_validator("symbol")(normalize_symbol)


class FromSignalOrderRequest(BaseModel):
    symbol: str
    quantity: int = Field(gt=0, le=1_000_000)
    order_type: OrderType = "MARKET"
    side: OrderSide | None = None
    stop_price: float | None = Field(default=None, gt=0)
    limit_price: float | None = Field(default=None, gt=0)
    user_confirmed: bool = True

    _symbol = field_validator("symbol")(normalize_symbol)


class JournalCreate(BaseModel):
    order_id: int | None = None
    symbol: str
    note: str = Field(min_length=1, max_length=2000)
    emotion: str | None = Field(default=None, max_length=80)
    mistake_tags: list[str] = Field(default_factory=list, max_length=8)

    _symbol = field_validator("symbol")(normalize_symbol)


class JournalUpdate(BaseModel):
    note: str = Field(min_length=1, max_length=2000)
    emotion: str | None = Field(default=None, max_length=80)
    mistake_tags: list[str] = Field(default_factory=list, max_length=8)


class BrokerOrderRequest(PaperOrderRequest):
    current_price: float
    signal_snapshot: dict[str, Any] | None = None
