from dataclasses import dataclass, field
from typing import Any

from app.analysis.market_regime import MarketRegimeResult
from app.analysis.support_resistance import SupportResistanceResult


@dataclass
class RuleScore:
    score: float
    bullish_points: float
    bearish_points: float
    reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class RuleBasedStrategy:
    def evaluate(
        self,
        feature: dict[str, Any],
        levels: SupportResistanceResult,
        regime: MarketRegimeResult,
    ) -> RuleScore:
        bullish = 0.0
        bearish = 0.0
        reasons: list[str] = []
        warnings: list[str] = []

        if feature["price_above_sma20"]:
            bullish += 14
            reasons.append("Fiyat SMA20 ortalamasının üzerinde.")
        else:
            bearish += 14
            reasons.append("Fiyat SMA20 ortalamasının altında.")
        if feature["price_above_sma50"]:
            bullish += 10
        else:
            bearish += 10
        if feature["sma20_above_sma50"]:
            bullish += 14
            reasons.append("SMA20, SMA50 ortalamasının üzerinde; trend yapısı pozitif.")
        else:
            bearish += 10

        histogram = feature["macd_histogram"]
        if histogram > 0:
            bullish += 14
            reasons.append("MACD histogram pozitif bölgede.")
        elif histogram < 0:
            bearish += 14
            reasons.append("MACD histogram negatif bölgede.")

        rsi = feature["rsi_14"]
        if 40 <= rsi <= 65:
            bullish += 10
            reasons.append("RSI aşırı alım bölgesinde değil ve pozitif aralıkta.")
        elif rsi > 72:
            bearish += 8
            warnings.append("RSI aşırı alım bölgesine yakın.")
        elif 0 < rsi < 30:
            bearish += 6
            warnings.append("RSI zayıf/aşırı satım bölgesinde.")

        volume_ratio = feature["volume_ratio"]
        if volume_ratio >= 1.05:
            if feature["momentum_5"] >= 0:
                bullish += 9
                reasons.append("Hacim 20 günlük ortalamanın üzerinde ve pozitif hareketi destekliyor.")
            else:
                bearish += 9
                warnings.append("Artan hacim negatif kısa vadeli harekete eşlik ediyor.")
        elif volume_ratio < 0.65:
            warnings.append("Düşük hacim sinyalin güvenini sınırlıyor.")

        if feature["momentum_5"] > 0.015:
            bullish += 8
            reasons.append("5 günlük momentum pozitif.")
        elif feature["momentum_5"] < -0.015:
            bearish += 8
            reasons.append("5 günlük momentum negatif.")
        if feature["momentum_20"] > 0.03:
            bullish += 7
        elif feature["momentum_20"] < -0.03:
            bearish += 7

        if levels.supports and abs(levels.supports[0].distance_percent) <= 4:
            bullish += 6
            reasons.append("Fiyat doğrulanmış destek bölgesine yakın.")
        if levels.resistances and abs(levels.resistances[0].distance_percent) <= 3:
            bullish = max(0, bullish - 5)
            warnings.append("Fiyat kısa vadeli direnç bölgesine yakın.")

        if feature["volatility_score"] >= 75:
            bearish += 8
            warnings.append("Çok yüksek oynaklık teknik sinyal kalitesini düşürüyor.")
        if regime.regime in {"BEARISH", "UNCERTAIN", "HIGH_VOLATILITY"}:
            warnings.append(f"Genel piyasa rejimi {regime.regime}.")

        raw = bullish - bearish
        return RuleScore(
            score=round(max(-100, min(100, raw)), 2),
            bullish_points=bullish,
            bearish_points=bearish,
            reasons=reasons,
            warnings=warnings,
        )

