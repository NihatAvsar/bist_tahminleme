import math
from datetime import date, timedelta

from app.services.indicators import calculate_indicators
from app.services.signal_engine import generate_signal


def make_rows(count: int = 240) -> list[dict]:
    start = date(2025, 1, 1)
    return [
        {
            "time": (start + timedelta(days=index)).isoformat(),
            "open": 100 + index,
            "high": 102 + index,
            "low": 99 + index,
            "close": 101 + index,
            "volume": 1_000_000 + index * 1_000,
        }
        for index in range(count)
    ]


def test_indicator_calculations_are_complete_and_finite() -> None:
    values = calculate_indicators(make_rows())
    latest = values[-1]

    assert len(values) == 240
    assert latest["sma20"] == sum(range(321, 341)) / 20
    assert latest["sma50"] is not None
    assert latest["sma100"] is not None
    assert latest["sma200"] is not None
    assert latest["ema12"] is not None
    assert latest["ema26"] is not None
    assert latest["ema50"] is not None
    assert latest["ema200"] is not None
    assert latest["rsi14"] == 100
    assert latest["bollinger_upper"] > latest["bollinger_middle"] > latest["bollinger_lower"]
    assert latest["atr14"] > 0
    assert latest["volume_sma20"] > 0
    assert latest["momentum"] > 0
    assert latest["momentum_5"] > 0
    assert latest["momentum_20"] > 0
    assert latest["return_60d"] > 0
    assert latest["distance_to_sma20"] > 0
    assert 0 <= latest["volatility_score"] <= 100
    assert all(
        not math.isnan(value)
        for value in latest.values()
        if isinstance(value, float)
    )


def test_short_history_uses_null_fallbacks_without_crashing() -> None:
    values = calculate_indicators(make_rows(10))
    assert values[-1]["sma20"] is None
    assert values[-1]["rsi14"] is None
    assert values[-1]["atr14"] is None

    signal = generate_signal("TEST", make_rows(10))
    assert signal["signal"] in {"BUY", "SELL", "HOLD"}
    assert signal["reasons"]
    assert "yatırım tavsiyesi değildir" in signal["disclaimer"]
