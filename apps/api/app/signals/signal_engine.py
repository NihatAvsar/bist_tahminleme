from __future__ import annotations

from datetime import datetime
from typing import Any

from app.analysis.feature_engineering import build_latest_features
from app.analysis.market_regime import MarketRegimeResult, analyze_market_regime
from app.analysis.support_resistance import calculate_support_resistance
from app.signals.explanation_engine import ExplanationEngine
from app.signals.ml_strategy import MLStrategy
from app.signals.risk_filter import RiskFilter
from app.signals.rule_based_strategy import RuleBasedStrategy
from app.signals.signal_repository import SignalRepository
from app.signals.signal_schema import SignalResult


class SignalEngine:
    VERSION = "hybrid-v2"

    def __init__(
        self,
        rule_strategy: RuleBasedStrategy | None = None,
        ml_strategy: MLStrategy | None = None,
        risk_filter: RiskFilter | None = None,
        explanation_engine: ExplanationEngine | None = None,
        repository: SignalRepository | None = None,
    ) -> None:
        self.rule_strategy = rule_strategy or RuleBasedStrategy()
        self.ml_strategy = ml_strategy or MLStrategy()
        self.risk_filter = risk_filter or RiskFilter()
        self.explanation_engine = explanation_engine or ExplanationEngine()
        self.repository = repository

    @staticmethod
    def _data_quality_score(rows: list[dict[str, Any]], latest_feature: dict[str, Any]) -> float:
        length_score = min(1.0, len(rows) / 200)
        important = ("rsi_14", "macd_histogram", "volume_ratio", "volatility_score")
        populated = sum(latest_feature.get(name) not in (None, 0) for name in important) / len(important)
        return round(0.75 * length_score + 0.25 * populated, 4)

    def generate(
        self,
        symbol: str,
        rows: list[dict[str, Any]],
        provider_source: str = "unknown",
        index_change_percent: float | None = None,
        persist: bool = True,
        allow_trained_model: bool = True,
        timeframe: str = "1D",
        provider: str = "mock",
        source: str = "mock",
        is_delayed: bool = True,
        delay_minutes: int = 15,
    ) -> SignalResult:
        if not rows:
            raise ValueError("Sinyal üretmek için OHLCV verisi gerekir.")
        regime = analyze_market_regime(rows, index_change_percent)
        levels = calculate_support_resistance(symbol, rows)
        feature = build_latest_features(symbol, rows, regime.score)
        quality_score = self._data_quality_score(rows, feature)
        rule = self.rule_strategy.evaluate(feature, levels, regime)
        ml = self.ml_strategy.predict_features(feature, allow_trained_model)
        directional_score = 0.68 * rule.score + 0.32 * ml.score
        risk = self.risk_filter.assess(feature, levels, quality_score, directional_score)
        pre_risk_score = directional_score + regime.adjustment
        final_score = pre_risk_score * (1 - risk.penalty / 120)
        final_score = round(max(-100, min(100, final_score)), 2)

        signal = "BUY" if final_score >= 35 else "SELL" if final_score <= -35 else "HOLD"
        if risk.level == "HIGH" and signal != "HOLD" and abs(final_score) < 55:
            signal = "HOLD"

        alignment = 1 - min(1.0, abs(rule.score - ml.score) / 200)
        score_strength = min(1.0, abs(final_score) / 70)
        confidence = (
            0.18
            + 0.30 * score_strength
            + 0.14 * alignment
            + 0.16 * quality_score
            + 0.12 * ml.confidence
            + 0.05 * regime.confidence
            - risk.penalty / 250
        )
        
        # Veri kalitesi sinyal güvenini etkilesin
        quality_penalty_applied = False
        if quality_score < 0.85:
            confidence -= 0.15 * (1.0 - quality_score)
            quality_penalty_applied = True
            
        confidence = max(0.25, min(0.95, confidence))
        if signal == "HOLD":
            confidence = min(confidence, 0.68)
            
        reasons, warnings, invalidations = self.explanation_engine.build(
            signal,
            rule,
            risk,
            regime,
            levels,
        )
        
        if quality_penalty_applied:
            warnings.append("Veri kalitesi düşük olduğu için model güven skoru düşürüldü.")
            if quality_score < 0.60:
                signal = "HOLD"
                warnings.append("Veri kalitesi kritik derecede düşük olduğu için sinyal TUT (HOLD) olarak belirlendi.")

        labels = {
            "BUY": "AL eğilimli model sinyali",
            "SELL": "SAT eğilimli model sinyali",
            "HOLD": "TUT model sinyali",
        }
        support = levels.supports[0].price if levels.supports else None
        resistance = levels.resistances[0].price if levels.resistances else None
        result = SignalResult(
            symbol=symbol.upper(),
            timeframe=timeframe,
            signal=signal,
            label=labels[signal],
            confidence=round(confidence, 2),
            risk=risk.level,
            rule_score=rule.score,
            ml_score=ml.score,
            ml_confidence=ml.confidence,
            risk_penalty=risk.penalty,
            market_regime=regime.regime,
            market_regime_adjustment=regime.adjustment,
            final_score=final_score,
            summary=(
                f"{labels[signal]} üretildi. Kural skoru {rule.score:.1f}, "
                f"ML skoru {ml.score:.1f}, final skor {final_score:.1f}."
            ),
            reasons=reasons,
            warnings=warnings,
            risk_factors=warnings or ["Belirgin ek risk faktörü saptanmadı."],
            invalidations=invalidations,
            support=support,
            resistance=resistance,
            data_quality_score=quality_score,
            data_timestamp=datetime.fromisoformat(str(rows[-1].get("time") or rows[-1].get("timestamp"))),
            model_version=f"{self.VERSION}/{ml.model_version}",
            provider_source=provider_source,
            provider=provider,
            source=source,
            is_delayed=is_delayed,
            delay_minutes=delay_minutes,
        )
        if persist and self.repository is not None:
            self.repository.save(result)
        return result
