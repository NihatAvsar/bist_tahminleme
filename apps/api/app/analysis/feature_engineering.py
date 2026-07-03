from __future__ import annotations

from typing import Any

from .indicators import calculate_indicators
from .support_resistance import calculate_support_resistance


FEATURE_NAMES = [
    "rsi_14",
    "macd_histogram",
    "price_above_sma20",
    "price_above_sma50",
    "sma20_above_sma50",
    "close_to_support",
    "close_to_resistance",
    "volume_ratio",
    "volatility_score",
    "atr_percent",
    "momentum_5",
    "momentum_20",
    "return_5d",
    "return_20d",
    "distance_to_sma20",
    "distance_to_sma50",
    "market_regime_score",
]


def _value_or_zero(value: float | None) -> float:
    return 0.0 if value is None else float(value)


def _build_feature(
    row: dict[str, Any],
    indicator: dict[str, Any],
    levels,
    market_regime_score: float,
) -> dict[str, Any]:
    close = float(row["close"])
    support_distance = abs(levels.supports[0].distance_percent) / 100 if levels.supports else 1.0
    resistance_distance = abs(levels.resistances[0].distance_percent) / 100 if levels.resistances else 1.0
    atr_value = indicator["atr14"]
    sma20 = indicator["sma20"]
    sma50 = indicator["sma50"]
    return {
        "time": row.get("time") or row.get("timestamp"),
        "rsi_14": _value_or_zero(indicator["rsi14"]),
        "macd_histogram": _value_or_zero(indicator["macd_histogram"]),
        "price_above_sma20": int(sma20 is not None and close > sma20),
        "price_above_sma50": int(sma50 is not None and close > sma50),
        "sma20_above_sma50": int(sma20 is not None and sma50 is not None and sma20 > sma50),
        "close_to_support": max(0.0, 1 - support_distance / 0.08),
        "close_to_resistance": max(0.0, 1 - resistance_distance / 0.08),
        "volume_ratio": _value_or_zero(indicator["volume_ratio"]),
        "volatility_score": _value_or_zero(indicator["volatility_score"]),
        "atr_percent": 0.0 if atr_value is None or close == 0 else atr_value / close,
        "momentum_5": _value_or_zero(indicator["momentum_5"]),
        "momentum_20": _value_or_zero(indicator["momentum_20"]),
        "return_5d": _value_or_zero(indicator["return_5d"]),
        "return_20d": _value_or_zero(indicator["return_20d"]),
        "distance_to_sma20": _value_or_zero(indicator["distance_to_sma20"]),
        "distance_to_sma50": _value_or_zero(indicator["distance_to_sma50"]),
        "market_regime_score": market_regime_score,
    }


def build_feature_rows(
    symbol: str,
    rows: list[dict[str, Any]],
    market_regime_score: float = 0,
) -> list[dict[str, Any]]:
    """Her satır için yalnızca o satıra kadar bilinen veriyi kullanır."""
    indicators = calculate_indicators(rows)
    features = []
    for index, (row, indicator) in enumerate(zip(rows, indicators)):
        recent = rows[max(0, index - 119) : index + 1]
        levels = calculate_support_resistance(symbol, recent)
        features.append(_build_feature(row, indicator, levels, market_regime_score))
    return features


def build_latest_features(
    symbol: str,
    rows: list[dict[str, Any]],
    market_regime_score: float = 0,
) -> dict[str, Any]:
    if not rows:
        return {name: 0.0 for name in FEATURE_NAMES}
    indicator = calculate_indicators(rows)[-1]
    levels = calculate_support_resistance(symbol, rows)
    return _build_feature(rows[-1], indicator, levels, market_regime_score)


def feature_vector(feature: dict[str, Any]) -> list[float]:
    return [float(feature.get(name, 0) or 0) for name in FEATURE_NAMES]
