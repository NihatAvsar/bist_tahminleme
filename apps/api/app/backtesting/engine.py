from __future__ import annotations

import math
from datetime import date
from statistics import mean, pstdev
from typing import Any

from app.signals.signal_engine import SignalEngine


class ProfessionalBacktestEngine:
    """Long-only, bir sonraki bar açılışında işlem yapan bias-korumalı motor."""

    def __init__(self, signal_engine: SignalEngine | None = None) -> None:
        self.signal_engine = signal_engine or SignalEngine()

    @staticmethod
    def _strategy_signal(result, strategy_type: str) -> str:
        if strategy_type == "rule_based":
            return "BUY" if result.rule_score >= 35 else "SELL" if result.rule_score <= -35 else "HOLD"
        if strategy_type == "ml_based":
            return "BUY" if result.ml_score >= 25 else "SELL" if result.ml_score <= -25 else "HOLD"
        return result.signal

    def run(
        self,
        symbol: str,
        rows: list[dict[str, Any]],
        initial_cash: float = 100_000,
        commission_rate: float = 0.001,
        slippage_rate: float = 0.0005,
        stop_loss_percent: float = 0.06,
        take_profit_percent: float = 0.12,
        max_position_percent: float = 0.5,
        strategy_type: str = "hybrid",
        timeframe: str = "1D",
        _decision_cache: dict[int, Any] | None = None,
    ) -> dict[str, Any]:
        if len(rows) < 220:
            raise ValueError("Backtest için en az 220 işlem günü gerekir.")
        if strategy_type not in {"rule_based", "ml_based", "hybrid", "buy_and_hold"}:
            raise ValueError("Desteklenmeyen strateji tipi.")

        warmup = 200
        cash = float(initial_cash)
        quantity = 0
        entry_price = 0.0
        entry_date = ""
        entry_commission = 0.0
        stop_price = 0.0
        take_price = 0.0
        trades: list[dict[str, Any]] = []
        equity_curve = [{"time": rows[warmup - 1]["time"], "value": round(cash, 2)}]
        peak = cash
        max_drawdown = 0.0
        warnings: list[str] = []

        def close_position(raw_price: float, current_row: dict, reason: str) -> None:
            nonlocal cash, quantity, entry_price, entry_date, entry_commission
            fill_price = raw_price * (1 - slippage_rate)
            proceeds = quantity * fill_price
            exit_commission = proceeds * commission_rate
            cash += proceeds - exit_commission
            gross_pnl = quantity * (fill_price - entry_price)
            net_pnl = gross_pnl - entry_commission - exit_commission
            entry_dt = date.fromisoformat(entry_date)
            exit_dt = date.fromisoformat(current_row["time"])
            trades.append(
                {
                    "entry_date": entry_date,
                    "exit_date": current_row["time"],
                    "entry_price": round(entry_price, 4),
                    "exit_price": round(fill_price, 4),
                    "quantity": quantity,
                    "gross_pnl": round(gross_pnl, 2),
                    "net_pnl": round(net_pnl, 2),
                    "fees": round(entry_commission + exit_commission, 2),
                    "return_percent": round(net_pnl / max(quantity * entry_price + entry_commission, 1) * 100, 2),
                    "duration_days": (exit_dt - entry_dt).days,
                    "reason": reason,
                }
            )
            quantity = 0
            entry_price = 0
            entry_date = ""
            entry_commission = 0

        for index in range(warmup, len(rows)):
            current = rows[index]
            open_price = float(current["open"])

            # Karar bir önceki bar kapanışında alınır; işlem mevcut bar açılışında gerçekleşir.
            if strategy_type == "buy_and_hold":
                decision = "BUY" if index == warmup else "HOLD"
            else:
                result = _decision_cache.get(index) if _decision_cache is not None else None
                if result is None:
                    known_rows = rows[:index]
                    result = self.signal_engine.generate(
                        symbol,
                        known_rows,
                        provider_source="backtest",
                        persist=False,
                        allow_trained_model=False,
                    )
                    if _decision_cache is not None:
                        _decision_cache[index] = result
                decision = self._strategy_signal(result, strategy_type)

            if quantity:
                low = float(current["low"])
                high = float(current["high"])
                if low <= stop_price and high >= take_price:
                    warnings.append(
                        f"{current['time']} barında stop ve take-profit birlikte görüldü; muhafazakâr olarak stop uygulandı."
                    )
                    close_position(stop_price, current, "Stop-loss (aynı bar muhafazakâr)")
                elif low <= stop_price:
                    close_position(min(open_price, stop_price), current, "Stop-loss")
                elif high >= take_price:
                    close_position(max(open_price, take_price), current, "Take-profit")
                elif decision == "SELL":
                    close_position(open_price, current, "Model SAT eğilimi")

            if quantity == 0 and decision == "BUY":
                fill_price = open_price * (1 + slippage_rate)
                budget = cash * max_position_percent
                quantity_to_buy = int(budget / (fill_price * (1 + commission_rate)))
                if quantity_to_buy > 0:
                    cost = quantity_to_buy * fill_price
                    commission = cost * commission_rate
                    cash -= cost + commission
                    quantity = quantity_to_buy
                    entry_price = fill_price
                    entry_date = current["time"]
                    entry_commission = commission
                    stop_price = fill_price * (1 - stop_loss_percent)
                    take_price = fill_price * (1 + take_profit_percent)

            equity = cash + quantity * float(current["close"])
            peak = max(peak, equity)
            max_drawdown = min(max_drawdown, equity / peak - 1)
            equity_curve.append({"time": current["time"], "value": round(equity, 2)})

        if quantity:
            close_position(float(rows[-1]["close"]), rows[-1], "Backtest sonu")
            equity_curve[-1]["value"] = round(cash, 2)

        final_value = cash
        total_return = final_value / initial_cash - 1
        benchmark_start = float(rows[warmup]["open"]) * (1 + slippage_rate)
        benchmark_end = float(rows[-1]["close"]) * (1 - slippage_rate)
        benchmark_return = (
            benchmark_end * (1 - commission_rate)
            / (benchmark_start * (1 + commission_rate))
            - 1
        )
        wins = [trade for trade in trades if trade["net_pnl"] > 0]
        losses = [trade for trade in trades if trade["net_pnl"] < 0]
        gross_profit = sum(trade["net_pnl"] for trade in wins)
        gross_loss = abs(sum(trade["net_pnl"] for trade in losses))
        profit_factor = (
            min(99.0, gross_profit / gross_loss)
            if gross_loss
            else 99.0 if gross_profit > 0 else 0.0
        )
        equity_returns = [
            equity_curve[index]["value"] / equity_curve[index - 1]["value"] - 1
            for index in range(1, len(equity_curve))
            if equity_curve[index - 1]["value"] > 0
        ]
        sharpe_like = 0.0
        if len(equity_returns) > 1 and pstdev(equity_returns) > 0:
            sharpe_like = mean(equity_returns) / pstdev(equity_returns) * math.sqrt(252)
        if len(trades) < 5:
            warnings.append("İşlem sayısı düşük; performans metrikleri istatistiksel olarak zayıf olabilir.")
        if strategy_type == "ml_based":
            warnings.append("ML backtest skoru kaydedilmiş model kullanmaz; leakage-safe deterministik baseline kullanır.")

        best_trade = max(trades, key=lambda item: item["return_percent"]) if trades else None
        worst_trade = min(trades, key=lambda item: item["return_percent"]) if trades else None
        result = {
            "symbol": symbol.upper(),
            "strategy_type": strategy_type,
            "timeframe": timeframe,
            "start_date": rows[warmup]["time"],
            "end_date": rows[-1]["time"],
            "initial_cash": initial_cash,
            "final_value": round(final_value, 2),
            "total_return_percent": round(total_return * 100, 2),
            "benchmark_return_percent": round(benchmark_return * 100, 2),
            "benchmarks": {
                "buy_and_hold": round(benchmark_return * 100, 2),
                "cash": 0.0,
                "bist100": None,
                "bist100_note": "Benchmark verisi bulunamadı.",
            },
            "max_drawdown_percent": round(max_drawdown * 100, 2),
            "win_rate": round(len(wins) / len(trades), 4) if trades else 0.0,
            "profit_factor": round(profit_factor, 2),
            "total_trades": len(trades),
            "average_trade_duration_days": round(
                sum(trade["duration_days"] for trade in trades) / len(trades), 2
            ) if trades else 0.0,
            "sharpe_like_ratio": round(sharpe_like, 2),
            "equity_curve": equity_curve,
            "trades": trades,
            "best_trade": best_trade,
            "worst_trade": worst_trade,
            "warnings": list(dict.fromkeys(warnings)),
            "parameters": {
                "commission_rate": commission_rate,
                "slippage_rate": slippage_rate,
                "stop_loss_percent": stop_loss_percent,
                "take_profit_percent": take_profit_percent,
                "max_position_percent": max_position_percent,
            },
            "disclaimer": "Geçmiş performans gelecekteki sonuçların garantisi değildir. Yatırım tavsiyesi değildir.",
        }
        # Aşama 1/2 istemcileri için geriye dönük alanlar.
        result.update(
            initial_capital=initial_cash,
            final_equity=result["final_value"],
            total_return=result["total_return_percent"],
            benchmark_return=result["benchmark_return_percent"],
            max_drawdown=result["max_drawdown_percent"],
            trade_count=result["total_trades"],
            average_trade_days=result["average_trade_duration_days"],
            open_position=False,
        )
        return result

    def compare(
        self,
        symbol: str,
        rows: list[dict[str, Any]],
        strategies: list[str],
        **parameters,
    ) -> dict[str, Any]:
        decision_cache: dict[int, Any] = {}
        results = [
            self.run(
                symbol,
                rows,
                strategy_type=strategy,
                _decision_cache=decision_cache,
                **parameters,
            )
            for strategy in strategies
        ]
        best = max(results, key=lambda item: item["total_return_percent"])
        lowest_drawdown = max(results, key=lambda item: item["max_drawdown_percent"])
        stable = max(results, key=lambda item: item["sharpe_like_ratio"])
        return {
            "symbol": symbol.upper(),
            "results": results,
            "best_performance": best["strategy_type"],
            "lowest_drawdown": lowest_drawdown["strategy_type"],
            "most_stable": stable["strategy_type"],
            "disclaimer": "Strateji karşılaştırması geçmiş veriye dayanır; yatırım tavsiyesi değildir.",
        }
