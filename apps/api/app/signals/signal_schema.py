from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


SignalType = Literal["BUY", "SELL", "HOLD"]
RiskLevel = Literal["LOW", "MEDIUM", "HIGH"]


class SignalResult(BaseModel):
    symbol: str
    signal: SignalType
    label: str
    confidence: float = Field(ge=0, le=1)
    risk: RiskLevel
    timeframe: str = "1D"
    rule_score: float = Field(ge=-100, le=100)
    ml_score: float = Field(ge=-100, le=100)
    ml_confidence: float = Field(ge=0, le=1)
    risk_penalty: float = Field(ge=0, le=100)
    market_regime: str
    market_regime_adjustment: float = Field(ge=-30, le=30)
    final_score: float = Field(ge=-100, le=100)
    summary: str
    reasons: list[str]
    warnings: list[str]
    risk_factors: list[str]
    invalidations: list[str]
    support: float | None = None
    resistance: float | None = None
    data_quality_score: float = Field(ge=0, le=1)
    data_timestamp: datetime
    model_version: str
    provider_source: str
    provider: str = "mock"
    source: str = "mock"
    is_delayed: bool = True
    delay_minutes: int = 15
    signal_generated_at: datetime = Field(default_factory=datetime.utcnow)
    disclaimer: str = "Bu çıktı yatırım tavsiyesi değildir."
