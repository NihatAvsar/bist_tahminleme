import math
from datetime import date, datetime, timedelta

from app.analysis.feature_engineering import build_feature_rows
from app.analysis.market_regime import MarketRegimeResult
from app.analysis.support_resistance import PriceLevel, SupportResistanceResult, calculate_support_resistance
from app.signals.explanation_engine import ExplanationEngine
from app.signals.ml_strategy import MLStrategy
from app.signals.risk_filter import RiskAssessment, RiskFilter
from app.signals.rule_based_strategy import RuleBasedStrategy, RuleScore
from app.signals.signal_engine import SignalEngine
from app.signals.signal_schema import SignalResult
from app.tests_helpers import trending_rows


def test_support_resistance_returns_nearby_ranked_levels() -> None:
    rows = trending_rows(240, oscillation=4)
    result = calculate_support_resistance("THYAO", rows)
    assert result.symbol == "THYAO"
    assert len(result.supports) <= 3
    assert len(result.resistances) <= 3
    assert all(level.price < result.current_price for level in result.supports)
    assert all(level.price > result.current_price for level in result.resistances)
    assert all(level.strength in {"LOW", "MEDIUM", "HIGH"} for level in result.supports + result.resistances)


def test_feature_engineering_does_not_change_past_when_future_is_appended() -> None:
    rows = trending_rows(260, oscillation=3)
    partial = build_feature_rows("THYAO", rows[:220])[-1]
    full_past = build_feature_rows("THYAO", rows)[219]
    assert partial == full_past


def test_rule_based_strategy_scores_positive_alignment() -> None:
    feature = {
        "price_above_sma20": 1,
        "price_above_sma50": 1,
        "sma20_above_sma50": 1,
        "macd_histogram": 2.0,
        "rsi_14": 55,
        "volume_ratio": 1.4,
        "momentum_5": 0.03,
        "momentum_20": 0.08,
        "volatility_score": 35,
    }
    levels = SupportResistanceResult(
        symbol="THYAO",
        current_price=100,
        supports=[PriceLevel(price=97, strength="HIGH", touch_count=4, distance_percent=-3, volume_score=1.5)],
        resistances=[PriceLevel(price=110, strength="MEDIUM", touch_count=2, distance_percent=10, volume_score=1.0)],
    )
    regime = MarketRegimeResult(regime="BULLISH", score=45, adjustment=15, confidence=0.8)
    result = RuleBasedStrategy().evaluate(feature, levels, regime)
    assert result.score >= 60
    assert len(result.reasons) >= 4


def test_risk_filter_penalizes_high_volatility_and_low_volume() -> None:
    feature = {
        "volatility_score": 90,
        "volume_ratio": 0.4,
        "atr_percent": 0.07,
        "rsi_14": 82,
    }
    levels = SupportResistanceResult(symbol="THYAO", current_price=100, supports=[], resistances=[])
    result = RiskFilter().assess(feature, levels, data_quality_score=0.7, directional_score=50)
    assert result.level == "HIGH"
    assert result.penalty >= 70
    assert len(result.warnings) >= 3


def test_explanation_engine_produces_turkish_reasons_and_invalidations() -> None:
    levels = SupportResistanceResult(
        symbol="THYAO",
        current_price=100,
        supports=[PriceLevel(price=96, strength="HIGH", touch_count=4, distance_percent=-4, volume_score=1.5)],
        resistances=[PriceLevel(price=107, strength="MEDIUM", touch_count=2, distance_percent=7, volume_score=1.0)],
    )
    rule = RuleScore(55, 70, 15, ["Fiyat SMA20 ortalamasının üzerinde."], [])
    risk = RiskAssessment(20, "MEDIUM", ["Oynaklık ortalamanın üzerinde."])
    regime = MarketRegimeResult(regime="BEARISH", score=-30, adjustment=-20, confidence=0.7)
    reasons, warnings, invalidations = ExplanationEngine().build("BUY", rule, risk, regime, levels)
    assert reasons
    assert any("piyasa rejimi" in warning.lower() for warning in warnings)
    assert any("96.00" in item for item in invalidations)


def test_signal_schema_enforces_score_contract_and_disclaimer() -> None:
    result = SignalResult(
        symbol="THYAO",
        signal="BUY",
        label="AL eğilimli model sinyali",
        confidence=0.72,
        risk="MEDIUM",
        rule_score=58,
        ml_score=41,
        ml_confidence=0.65,
        risk_penalty=18,
        market_regime="BULLISH",
        market_regime_adjustment=15,
        final_score=43,
        summary="Açıklanabilir model özeti.",
        reasons=["Trend pozitif."],
        warnings=["Direnç yakın."],
        risk_factors=["Direnç yakın."],
        invalidations=["Destek kırılırsa sinyal zayıflar."],
        data_quality_score=1,
        data_timestamp=datetime(2026, 1, 1),
        model_version="test-v1",
        provider_source="mock",
    )
    assert result.signal == "BUY"
    assert result.disclaimer == "Bu çıktı yatırım tavsiyesi değildir."


def test_signal_engine_records_requested_timeframe() -> None:
    result = SignalEngine().generate(
        "THYAO",
        trending_rows(260, oscillation=3),
        provider_source="yahoo",
        provider="yahoo",
        source="yahoo",
        timeframe="1H",
        persist=False,
    )
    assert result.timeframe == "1H"
    assert result.signal in {"BUY", "SELL", "HOLD"}
    assert 0 <= result.confidence <= 1


def test_ml_strategy_uses_time_split_and_can_save_load(tmp_path) -> None:
    start = date(2024, 1, 1)
    rows = []
    previous = 100.0
    for index in range(360):
        close = 100 + 11 * math.sin(index / 7) + index * 0.02
        rows.append(
            {
                "time": (start + timedelta(days=index)).isoformat(),
                "open": previous,
                "high": max(previous, close) + 1,
                "low": min(previous, close) - 1,
                "close": close,
                "volume": 1_000_000 + int(200_000 * (1 + math.sin(index / 9))),
            }
        )
        previous = close
    strategy = MLStrategy("logistic_regression", "test-ml-v1")
    metrics = strategy.train_model("THYAO", rows)
    assert metrics["train_samples"] > metrics["test_samples"] > 0
    assert metrics["split_index"] == metrics["train_samples"]

    model_path = tmp_path / "model.joblib"
    strategy.save_model(model_path)
    loaded = MLStrategy()
    loaded.load_model(model_path)
    prediction = loaded.predict_features(build_feature_rows("THYAO", rows)[-1])
    assert -100 <= prediction.score <= 100
    assert prediction.trained is True
