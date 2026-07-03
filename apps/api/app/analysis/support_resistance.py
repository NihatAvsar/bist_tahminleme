from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel


class PriceLevel(BaseModel):
    price: float
    strength: Literal["LOW", "MEDIUM", "HIGH"]
    touch_count: int
    distance_percent: float
    volume_score: float


class SupportResistanceResult(BaseModel):
    symbol: str
    current_price: float
    supports: list[PriceLevel]
    resistances: list[PriceLevel]


def _cluster_levels(candidates: list[tuple[float, float]], tolerance: float = 0.015) -> list[dict]:
    clusters: list[dict] = []
    for price, volume in sorted(candidates):
        match = next(
            (
                cluster
                for cluster in clusters
                if abs(price / cluster["price"] - 1) <= tolerance
            ),
            None,
        )
        if match:
            total_weight = match["volume"] + volume
            match["price"] = (
                match["price"] * match["volume"] + price * volume
            ) / total_weight
            match["volume"] = total_weight
            match["touches"] += 1
        else:
            clusters.append({"price": price, "volume": max(volume, 1), "touches": 1})
    return clusters


def calculate_support_resistance(
    symbol: str,
    rows: list[dict[str, Any]],
    lookback: int = 120,
) -> SupportResistanceResult:
    if not rows:
        return SupportResistanceResult(symbol=symbol.upper(), current_price=0, supports=[], resistances=[])
    recent = rows[-lookback:]
    current = float(recent[-1]["close"])
    volumes = [float(row.get("volume", 0)) for row in recent]
    average_volume = sum(volumes) / len(volumes) if volumes else 1
    lows: list[tuple[float, float]] = []
    highs: list[tuple[float, float]] = []

    for index in range(2, len(recent) - 2):
        row = recent[index]
        low = float(row["low"])
        high = float(row["high"])
        volume_weight = max(float(row.get("volume", 0)) / max(average_volume, 1), 0.25)
        if low <= min(float(recent[position]["low"]) for position in range(index - 2, index + 3)):
            lows.append((low, volume_weight))
        if high >= max(float(recent[position]["high"]) for position in range(index - 2, index + 3)):
            highs.append((high, volume_weight))

    # Klasik pivot seviyeleri az pivot bulunan sakin serilerde fallback sağlar.
    last = recent[-1]
    pivot = (float(last["high"]) + float(last["low"]) + float(last["close"])) / 3
    lows.extend([
        (2 * pivot - float(last["high"]), 1),
        (pivot - (float(last["high"]) - float(last["low"])), 0.8),
        (min(float(row["low"]) for row in recent[-20:]), 1.2),
    ])
    highs.extend([
        (2 * pivot - float(last["low"]), 1),
        (pivot + (float(last["high"]) - float(last["low"])), 0.8),
        (max(float(row["high"]) for row in recent[-20:]), 1.2),
    ])

    def convert(cluster: dict) -> PriceLevel:
        touches = cluster["touches"]
        volume_score = min(3.0, cluster["volume"] / max(touches, 1))
        strength = "HIGH" if touches >= 4 or (touches >= 2 and volume_score >= 1.3) else "MEDIUM" if touches >= 2 else "LOW"
        return PriceLevel(
            price=round(cluster["price"], 2),
            strength=strength,
            touch_count=touches,
            distance_percent=round((cluster["price"] / current - 1) * 100, 2),
            volume_score=round(volume_score, 2),
        )

    supports = [convert(cluster) for cluster in _cluster_levels(lows) if cluster["price"] < current]
    resistances = [convert(cluster) for cluster in _cluster_levels(highs) if cluster["price"] > current]
    supports.sort(key=lambda level: (abs(level.distance_percent), -level.touch_count))
    resistances.sort(key=lambda level: (abs(level.distance_percent), -level.touch_count))
    return SupportResistanceResult(
        symbol=symbol.upper(),
        current_price=round(current, 2),
        supports=supports[:3],
        resistances=resistances[:3],
    )


def simple_support_resistance(rows: list[dict[str, Any]], window: int = 20) -> dict[str, float]:
    if not rows:
        return {"support": 0.0, "resistance": 0.0}
    recent = rows[-window:]
    return {
        "support": round(min(float(row["low"]) for row in recent), 2),
        "resistance": round(max(float(row["high"]) for row in recent), 2),
    }

