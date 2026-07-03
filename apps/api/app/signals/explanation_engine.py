from app.analysis.market_regime import MarketRegimeResult
from app.analysis.support_resistance import SupportResistanceResult
from app.signals.risk_filter import RiskAssessment
from app.signals.rule_based_strategy import RuleScore


class ExplanationEngine:
    def build(
        self,
        signal: str,
        rule: RuleScore,
        risk: RiskAssessment,
        regime: MarketRegimeResult,
        levels: SupportResistanceResult,
    ) -> tuple[list[str], list[str], list[str]]:
        reasons = list(dict.fromkeys(rule.reasons))[:6]
        warnings = list(dict.fromkeys(rule.warnings + risk.warnings))
        if regime.adjustment < 0:
            warnings.append(
                f"Genel piyasa rejimi {regime.regime} olduğu için güven skoru düşürüldü."
            )
        elif regime.adjustment > 0:
            reasons.append(
                f"Genel piyasa rejimi {regime.regime} ve yönü destekliyor."
            )

        invalidations = []
        if levels.supports:
            support = levels.supports[0].price
            invalidations.append(
                f"Fiyat {support:.2f} desteğinin altına inerse pozitif görünüm zayıflar."
            )
        if levels.resistances:
            resistance = levels.resistances[0].price
            invalidations.append(
                f"Fiyat {resistance:.2f} direncini aşamazsa momentum sınırlı kalabilir."
            )
        if signal == "BUY":
            invalidations.append("MACD histogram tekrar negatife dönerse sinyal zayıflar.")
        elif signal == "SELL":
            invalidations.append("Fiyat SMA20 üzerine yerleşirse negatif görünüm zayıflar.")
        else:
            invalidations.append("Trend, hacim ve momentum aynı yönde güçlenirse TUT görünümü değişebilir.")
        return reasons[:7], list(dict.fromkeys(warnings))[:6], invalidations[:4]

