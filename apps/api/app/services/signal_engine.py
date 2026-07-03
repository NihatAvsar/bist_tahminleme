"""Eski saf fonksiyon API'si için hibrit motor uyumluluk katmanı."""

from typing import Any

from app.signals.signal_engine import SignalEngine

_engine = SignalEngine()


def generate_signal(symbol: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    return _engine.generate(symbol, rows, persist=False).model_dump(mode="json")

