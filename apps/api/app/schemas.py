from datetime import date
import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


def normalize_symbol(value: str) -> str:
    value = value.strip().upper()
    # BIST'te A1CAP ve A1YEN gibi harf-rakam birleşimi semboller bulunur.
    # Nokta, boşluk ve sağlayıcı uzantıları (.IS vb.) yine kabul edilmez.
    if not re.fullmatch(r"[A-Z][A-Z0-9]{2,7}", value):
        raise ValueError("Geçersiz BIST sembolü")
    return value


class WatchlistCreate(BaseModel):
    symbol: str
    note: str = Field(default="", max_length=500)
    favorite: bool = False
    _symbol = field_validator("symbol")(normalize_symbol)


class PortfolioCreate(BaseModel):
    symbol: str
    quantity: int = Field(gt=0, le=10_000_000)
    average_cost: float = Field(gt=0)
    purchase_date: date
    note: str = Field(default="", max_length=500)
    _symbol = field_validator("symbol")(normalize_symbol)


class PortfolioUpdate(BaseModel):
    quantity: int = Field(gt=0, le=10_000_000)
    average_cost: float = Field(gt=0)
    note: str = Field(default="", max_length=500)


class BacktestRequest(BaseModel):
    symbol: str = "THYAO"
    start_date: date | None = None
    end_date: date | None = None
    initial_cash: float = Field(default=100_000, gt=1000)
    commission_rate: float = Field(default=0.001, ge=0, le=0.05)
    slippage_rate: float = Field(default=0.0005, ge=0, le=0.05)
    stop_loss_percent: float = Field(default=0.06, gt=0, le=0.5)
    take_profit_percent: float = Field(default=0.12, gt=0, le=1)
    max_position_percent: float = Field(default=0.5, gt=0, le=1)
    strategy_type: Literal["rule_based", "ml_based", "hybrid", "buy_and_hold"] = "hybrid"
    timeframe: str = Field(default="1D", pattern=r"^[0-9]+[mhdwDWM]$")
    data_source: Literal["live_provider", "database_real"] = "live_provider"
    _symbol = field_validator("symbol")(normalize_symbol)

    @model_validator(mode="before")
    @classmethod
    def map_legacy_fields(cls, data):
        if isinstance(data, dict):
            values = dict(data)
            aliases = {
                "initial_capital": "initial_cash",
                "stop_loss": "stop_loss_percent",
                "take_profit": "take_profit_percent",
                "max_position_size": "max_position_percent",
            }
            for old, new in aliases.items():
                if new not in values and old in values:
                    values[new] = values[old]
            return values
        return data

    @model_validator(mode="after")
    def validate_date_range(self):
        if self.start_date and self.end_date and self.start_date >= self.end_date:
            raise ValueError("Başlangıç tarihi bitiş tarihinden önce olmalıdır")
        return self


class BacktestCompareRequest(BacktestRequest):
    strategies: list[Literal["rule_based", "ml_based", "hybrid", "buy_and_hold"]] = Field(
        default_factory=lambda: ["rule_based", "ml_based", "hybrid", "buy_and_hold"],
        min_length=2,
        max_length=4,
    )


class PaperOrderCreate(BaseModel):
    symbol: str
    side: Literal["BUY", "SELL"]
    quantity: int = Field(gt=0, le=1_000_000)
    order_type: Literal["MARKET", "LIMIT", "STOP_LOSS", "TAKE_PROFIT"] = "MARKET"
    price: float | None = Field(default=None, gt=0)
    stop_price: float | None = Field(default=None, gt=0)
    limit_price: float | None = Field(default=None, gt=0)
    _symbol = field_validator("symbol")(normalize_symbol)
