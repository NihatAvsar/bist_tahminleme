from typing import Any, Literal

from pydantic import BaseModel, Field

from .indicators import calculate_indicators


Regime = Literal["BULLISH", "BEARISH", "SIDEWAYS", "HIGH_VOLATILITY", "LOW_VOLUME", "UNCERTAIN"]


class MarketRegimeResult(BaseModel):
    regime: Regime
    score: float
    adjustment: float
    confidence: float
    reasons: list[str] = Field(default_factory=list)


def analyze_market_regime(
    rows: list[dict[str, Any]],
    index_change_percent: float | None = None,
) -> MarketRegimeResult:
    if len(rows) < 50:
        return MarketRegimeResult(
            regime="UNCERTAIN",
            score=0,
            adjustment=-5,
            confidence=0.25,
            reasons=["Piyasa rejimi için yeterli geçmiş veri bulunmuyor."],
        )
    latest = calculate_indicators(rows)[-1]
    close = float(rows[-1]["close"])
    score = 0.0
    reasons = []
    if latest["sma20"] and latest["sma50"]:
        if close > latest["sma20"] > latest["sma50"]:
            score += 35
            reasons.append("Fiyat ve kısa vadeli ortalamalar yükseliş düzeninde.")
        elif close < latest["sma20"] < latest["sma50"]:
            score -= 35
            reasons.append("Fiyat ve kısa vadeli ortalamalar düşüş düzeninde.")
    momentum = latest["momentum_20"] or 0
    score += max(-25, min(25, momentum * 250))
    if momentum > 0.03:
        reasons.append("20 günlük piyasa momentumu pozitif.")
    elif momentum < -0.03:
        reasons.append("20 günlük piyasa momentumu negatif.")
    if index_change_percent is not None:
        score += max(-15, min(15, index_change_percent * 4))
    volatility = latest["volatility_score"] or 0
    volume_ratio = latest["volume_ratio"] or 1
    if volatility >= 75:
        return MarketRegimeResult(
            regime="HIGH_VOLATILITY",
            score=round(score, 2),
            adjustment=-20,
            confidence=0.8,
            reasons=reasons + ["Piyasa oynaklığı çok yüksek."],
        )
    if volume_ratio < 0.65:
        return MarketRegimeResult(
            regime="LOW_VOLUME",
            score=round(score, 2),
            adjustment=-10,
            confidence=0.65,
            reasons=reasons + ["Piyasa hacmi 20 günlük ortalamanın belirgin altında."],
        )
    if score >= 25:
        regime, adjustment = "BULLISH", 15
    elif score <= -25:
        regime, adjustment = "BEARISH", -20
    elif abs(score) <= 10:
        regime, adjustment = "SIDEWAYS", -3
    else:
        regime, adjustment = "UNCERTAIN", -7
    return MarketRegimeResult(
        regime=regime,
        score=round(score, 2),
        adjustment=adjustment,
        confidence=min(0.9, 0.5 + abs(score) / 200),
        reasons=reasons or ["Piyasa göstergeleri belirgin bir yön üretmiyor."],
    )

