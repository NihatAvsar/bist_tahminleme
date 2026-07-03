from __future__ import annotations

import math
from statistics import mean, pstdev
from typing import Any, Callable


Number = float | int


def rolling(
    values: list[float],
    window: int,
    function: Callable[[list[float]], float],
) -> list[float | None]:
    if window <= 0:
        raise ValueError("Pencere pozitif olmalıdır.")
    return [
        None if index + 1 < window else function(values[index + 1 - window : index + 1])
        for index in range(len(values))
    ]


def sma(values: list[Number], window: int) -> list[float | None]:
    return rolling([float(value) for value in values], window, mean)


def ema(values: list[Number], window: int) -> list[float | None]:
    if not values:
        return []
    floats = [float(value) for value in values]
    result: list[float | None] = [None] * len(floats)
    if len(floats) < window:
        return result
    seed = mean(floats[:window])
    result[window - 1] = seed
    alpha = 2 / (window + 1)
    current = seed
    for index in range(window, len(floats)):
        current = floats[index] * alpha + current * (1 - alpha)
        result[index] = current
    return result


def rsi(values: list[Number], window: int = 14) -> list[float | None]:
    floats = [float(value) for value in values]
    result: list[float | None] = [None] * len(floats)
    if len(floats) <= window:
        return result
    changes = [floats[index] - floats[index - 1] for index in range(1, len(floats))]
    average_gain = mean(max(change, 0) for change in changes[:window])
    average_loss = mean(abs(min(change, 0)) for change in changes[:window])
    result[window] = 100 if average_loss == 0 else 100 - 100 / (1 + average_gain / average_loss)
    for index in range(window + 1, len(floats)):
        change = changes[index - 1]
        average_gain = (average_gain * (window - 1) + max(change, 0)) / window
        average_loss = (average_loss * (window - 1) + abs(min(change, 0))) / window
        result[index] = 100 if average_loss == 0 else 100 - 100 / (1 + average_gain / average_loss)
    return result


def true_range(rows: list[dict[str, Any]]) -> list[float]:
    ranges = []
    for index, row in enumerate(rows):
        high = float(row["high"])
        low = float(row["low"])
        if index == 0:
            ranges.append(high - low)
        else:
            previous_close = float(rows[index - 1]["close"])
            ranges.append(max(high - low, abs(high - previous_close), abs(low - previous_close)))
    return ranges


def atr(rows: list[dict[str, Any]], window: int = 14) -> list[float | None]:
    ranges = true_range(rows)
    result: list[float | None] = [None] * len(rows)
    if len(ranges) < window:
        return result
    current = mean(ranges[:window])
    result[window - 1] = current
    for index in range(window, len(ranges)):
        current = (current * (window - 1) + ranges[index]) / window
        result[index] = current
    return result


def stochastic_rsi(rsi_values: list[float | None], window: int = 14) -> list[float | None]:
    result: list[float | None] = []
    for index, value in enumerate(rsi_values):
        recent = [
            item
            for item in rsi_values[max(0, index - window + 1) : index + 1]
            if item is not None
        ]
        if value is None or len(recent) < window or max(recent) == min(recent):
            result.append(None)
        else:
            result.append((value - min(recent)) / (max(recent) - min(recent)) * 100)
    return result


def percentage_change(values: list[float], periods: int) -> list[float | None]:
    return [
        None if index < periods or values[index - periods] == 0 else values[index] / values[index - periods] - 1
        for index in range(len(values))
    ]


def calculate_indicators(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Yalnızca mevcut ve geçmiş satırları kullanan nedensel indikatör matrisi."""
    if not rows:
        return []
    closes = [float(row["close"]) for row in rows]
    volumes = [float(row["volume"]) for row in rows]

    sma_values = {window: sma(closes, window) for window in (20, 50, 100, 200)}
    ema_values = {window: ema(closes, window) for window in (12, 26, 50, 200)}
    rsi14 = rsi(closes, 14)
    ema12 = ema_values[12]
    ema26 = ema_values[26]
    macd: list[float | None] = [
        None if fast is None or slow is None else fast - slow
        for fast, slow in zip(ema12, ema26)
    ]
    macd_seed = [value for value in macd if value is not None]
    macd_signal_compact = ema(macd_seed, 9)
    macd_signal: list[float | None] = [None] * (len(macd) - len(macd_seed)) + macd_signal_compact
    std20 = rolling(closes, 20, pstdev)
    atr14 = atr(rows, 14)
    stochastic = stochastic_rsi(rsi14)
    volume_sma20 = sma(volumes, 20)
    changes = {period: percentage_change(closes, period) for period in (5, 10, 20, 60)}

    result = []
    for index, row in enumerate(rows):
        volatility = None
        if index >= 20:
            returns = [
                closes[position] / closes[position - 1] - 1
                for position in range(index - 19, index + 1)
                if closes[position - 1] != 0
            ]
            volatility = pstdev(returns) * math.sqrt(252) if len(returns) > 1 else 0.0
        middle = sma_values[20][index]
        deviation = std20[index]
        current_macd = macd[index]
        current_signal = macd_signal[index]
        volume_average = volume_sma20[index]

        def distance(window: int) -> float | None:
            average = sma_values[window][index]
            return None if average in (None, 0) else closes[index] / average - 1

        item = {
            "time": row.get("time") or row.get("timestamp"),
            "sma20": sma_values[20][index],
            "sma50": sma_values[50][index],
            "sma100": sma_values[100][index],
            "sma200": sma_values[200][index],
            "ema12": ema_values[12][index],
            "ema26": ema_values[26][index],
            "ema50": ema_values[50][index],
            "ema200": ema_values[200][index],
            "rsi14": rsi14[index],
            "macd": current_macd,
            "macd_signal": current_signal,
            "macd_histogram": None if current_macd is None or current_signal is None else current_macd - current_signal,
            "bollinger_upper": None if middle is None or deviation is None else middle + 2 * deviation,
            "bollinger_middle": middle,
            "bollinger_lower": None if middle is None or deviation is None else middle - 2 * deviation,
            "atr14": atr14[index],
            "stochastic_rsi": stochastic[index],
            "volume_sma20": volume_average,
            "volume_ratio": None if volume_average in (None, 0) else volumes[index] / volume_average,
            "momentum_5": changes[5][index],
            "momentum_10": changes[10][index],
            "momentum_20": changes[20][index],
            "momentum": changes[10][index],
            "rate_of_change": None if changes[10][index] is None else changes[10][index] * 100,
            "return_5d": changes[5][index],
            "return_20d": changes[20][index],
            "return_60d": changes[60][index],
            "volatility": volatility,
            "volatility_score": None if volatility is None else min(100.0, volatility / 0.65 * 100),
            "distance_to_sma20": distance(20),
            "distance_to_sma50": distance(50),
            "distance_to_sma100": distance(100),
            "distance_to_sma200": distance(200),
        }
        result.append(item)
    return result

