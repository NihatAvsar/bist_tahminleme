from types import SimpleNamespace

from app.backtesting.engine import ProfessionalBacktestEngine
from app.tests_helpers import trending_rows


class OneEntryEngine:
    def __init__(self) -> None:
        self.seen_lengths: list[int] = []

    def generate(self, symbol, rows, **kwargs):
        self.seen_lengths.append(len(rows))
        signal = "BUY" if len(rows) == 200 else "HOLD"
        return SimpleNamespace(signal=signal, rule_score=60 if signal == "BUY" else 0, ml_score=50 if signal == "BUY" else 0)


def test_backtest_basic_metrics_and_trade_list() -> None:
    engine = ProfessionalBacktestEngine(OneEntryEngine())
    result = engine.run("THYAO", trending_rows(230), take_profit_percent=0.03)
    assert result["final_value"] > 0
    assert result["total_trades"] >= 1
    assert result["equity_curve"]
    assert "profit_factor" in result
    assert result["disclaimer"].endswith("Yatırım tavsiyesi değildir.")


def test_backtest_never_passes_current_or_future_bar_to_signal() -> None:
    signal_engine = OneEntryEngine()
    rows = trending_rows(225)
    ProfessionalBacktestEngine(signal_engine).run("THYAO", rows)
    assert signal_engine.seen_lengths[0] == 200
    assert signal_engine.seen_lengths[-1] == len(rows) - 1
    assert max(signal_engine.seen_lengths) < len(rows)


def test_commission_and_slippage_reduce_final_value() -> None:
    rows = trending_rows(230)
    frictionless = ProfessionalBacktestEngine(OneEntryEngine()).run(
        "THYAO",
        rows,
        commission_rate=0,
        slippage_rate=0,
        take_profit_percent=0.04,
    )
    costly = ProfessionalBacktestEngine(OneEntryEngine()).run(
        "THYAO",
        rows,
        commission_rate=0.01,
        slippage_rate=0.01,
        take_profit_percent=0.04,
    )
    assert costly["final_value"] < frictionless["final_value"]
    assert costly["trades"][0]["fees"] > 0


def test_stop_loss_and_take_profit_are_applied() -> None:
    stop_rows = trending_rows(225, daily_drift=0)
    stop_rows[201]["low"] = stop_rows[200]["open"] * 0.8
    stop_result = ProfessionalBacktestEngine(OneEntryEngine()).run(
        "THYAO",
        stop_rows,
        stop_loss_percent=0.05,
        take_profit_percent=0.5,
    )
    assert "Stop-loss" in stop_result["trades"][0]["reason"]

    take_rows = trending_rows(225, daily_drift=0)
    take_rows[201]["high"] = take_rows[200]["open"] * 1.2
    take_result = ProfessionalBacktestEngine(OneEntryEngine()).run(
        "THYAO",
        take_rows,
        stop_loss_percent=0.5,
        take_profit_percent=0.05,
    )
    assert take_result["trades"][0]["reason"] == "Take-profit"


def test_strategy_comparison_returns_rankings() -> None:
    result = ProfessionalBacktestEngine(OneEntryEngine()).compare(
        "THYAO",
        trending_rows(225),
        ["rule_based", "ml_based", "hybrid", "buy_and_hold"],
    )
    assert len(result["results"]) == 4
    assert result["best_performance"] in {"rule_based", "ml_based", "hybrid", "buy_and_hold"}
    assert result["lowest_drawdown"] in {"rule_based", "ml_based", "hybrid", "buy_and_hold"}
