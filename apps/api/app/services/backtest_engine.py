"""Eski fonksiyon imzası için profesyonel backtest motoru uyumluluğu."""

from typing import Any

from app.backtesting.engine import ProfessionalBacktestEngine


def run_backtest(
    symbol: str,
    rows: list[dict[str, Any]],
    initial_capital: float,
    commission_rate: float,
    stop_loss: float,
    take_profit: float,
    max_position_size: float,
) -> dict[str, Any]:
    return ProfessionalBacktestEngine().run(
        symbol,
        rows,
        initial_cash=initial_capital,
        commission_rate=commission_rate,
        stop_loss_percent=stop_loss,
        take_profit_percent=take_profit,
        max_position_percent=max_position_size,
    )
