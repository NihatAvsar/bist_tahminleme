from dataclasses import dataclass, field
from typing import Any

from app.analysis.support_resistance import SupportResistanceResult


@dataclass
class RiskAssessment:
    penalty: float
    level: str
    warnings: list[str] = field(default_factory=list)


class RiskFilter:
    def assess(
        self,
        feature: dict[str, Any],
        levels: SupportResistanceResult,
        data_quality_score: float,
        directional_score: float,
    ) -> RiskAssessment:
        penalty = 0.0
        warnings: list[str] = []
        volatility = feature["volatility_score"]
        if volatility >= 80:
            penalty += 30
            warnings.append("Oynaklık çok yüksek; skor önemli ölçüde düşürüldü.")
        elif volatility >= 60:
            penalty += 15
            warnings.append("Oynaklık ortalamanın üzerinde.")
        if feature["volume_ratio"] < 0.6:
            penalty += 15
            warnings.append("Düşük hacim likidite ve sinyal güveni riski oluşturuyor.")
        if feature["atr_percent"] > 0.055:
            penalty += 20
            warnings.append("ATR/fiyat oranı yüksek; günlük fiyat aralığı geniş.")
        if feature["rsi_14"] > 78 or (0 < feature["rsi_14"] < 22):
            penalty += 12
            warnings.append("RSI uç bölgede.")
        if directional_score > 0 and levels.resistances and abs(levels.resistances[0].distance_percent) < 2:
            penalty += 12
            warnings.append("Pozitif skor yakın direnç nedeniyle sınırlandı.")
        if directional_score < 0 and levels.supports and abs(levels.supports[0].distance_percent) < 2:
            penalty += 8
            warnings.append("Negatif skor yakın destek nedeniyle sınırlandı.")
        if data_quality_score < 0.8:
            quality_penalty = (0.8 - data_quality_score) * 50
            penalty += quality_penalty
            warnings.append("Geçmiş veri uzunluğu/kalitesi sınırlı.")
        penalty = min(100.0, penalty)
        level = "HIGH" if penalty >= 50 else "MEDIUM" if penalty >= 22 else "LOW"
        return RiskAssessment(round(penalty, 2), level, warnings)

