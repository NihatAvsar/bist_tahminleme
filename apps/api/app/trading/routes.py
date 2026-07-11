from __future__ import annotations

from datetime import datetime
from typing import Any, Callable

from fastapi import APIRouter, HTTPException

from app.core.config import get_settings
from app.state import paper_account, paper_orders, paper_positions, trade_journal
from app.trading.exceptions import OrderNotFoundError, OrderRejectedError, TradingDisabledError
from app.trading.order_service import OrderService
from app.trading.paper_broker import PaperBroker
from app.trading.portfolio_service import PortfolioService
from app.trading.position_service import PositionService
from app.trading.real_broker_placeholder import RealBrokerPlaceholder
from app.trading.schemas import FromSignalOrderRequest, JournalCreate, JournalUpdate, PaperOrderRequest
from app.trading.trade_journal import TradeJournal, audit


def create_paper_trading_router(
    require_symbol: Callable[[str], str],
    latest_price: Callable[[str], float],
    get_signal: Callable[[str], dict[str, Any]],
    market_data: Any,
) -> APIRouter:
    router = APIRouter(prefix="/paper-trading", tags=["paper-trading"])
    portfolio = PortfolioService()
    broker = PaperBroker(latest_price)

    def resolve_rich_price(symbol: str) -> dict[str, Any]:
        # 1. Real latest quote
        try:
            quote = market_data.get_latest_quote(symbol)
            if quote and quote.price > 0:
                return {
                    "price": float(quote.price),
                    "price_source": "real_latest_quote",
                    "source": quote.source,
                    "provider": getattr(quote, "provider", "mock"),
                    "is_delayed": getattr(quote, "is_delayed", True),
                    "delay_minutes": getattr(quote, "delay_minutes", 15),
                }
        except Exception:
            pass

        # 2. Last daily close
        try:
            ohlcv = market_data.get_ohlcv(symbol, "1d")
            if ohlcv and ohlcv.data:
                latest_bar = ohlcv.data[-1]
                if latest_bar.close > 0:
                    return {
                        "price": float(latest_bar.close),
                        "price_source": "last_daily_close",
                        "source": ohlcv.source,
                        "provider": getattr(ohlcv, "provider", "mock"),
                        "is_delayed": getattr(ohlcv, "is_delayed", True),
                        "delay_minutes": getattr(ohlcv, "delay_minutes", 15),
                    }
        except Exception:
            pass

        raise OrderRejectedError("Bu sembol için güncel veya tarihsel fiyat verisi bulunamadı. Emir reddedildi.")

    order_service = OrderService(
        latest_price,
        lambda: portfolio.account_summary(latest_price),
        rich_price_lookup=resolve_rich_price,
    )
    position_service = PositionService()
    journal = TradeJournal()

    def map_trading_error(exc: Exception) -> HTTPException:
        if isinstance(exc, OrderNotFoundError):
            return HTTPException(status_code=404, detail=str(exc))
        if isinstance(exc, (OrderRejectedError, TradingDisabledError)):
            return HTTPException(status_code=400, detail=str(exc))
        return HTTPException(status_code=400, detail=str(exc))

    @router.get("/account")
    def account() -> dict[str, Any]:
        return broker.get_account()

    @router.post("/account/reset")
    def reset_account() -> dict[str, Any]:
        now = datetime.now().isoformat()
        paper_orders.clear()
        paper_positions.clear()
        trade_journal.clear()
        paper_account.clear()
        paper_account.update(
            {
                "id": 1,
                "user_id": 0,
                "user": "Paper user",
                "initial_cash": 100_000.0,
                "initial_balance": 100_000.0,
                "cash_balance": 100_000.0,
                "equity": 100_000.0,
                "realized_pnl": 0.0,
                "unrealized_pnl": 0.0,
                "currency": "TRY",
                "created_at": now,
                "updated_at": now,
            }
        )
        audit("PAPER_ACCOUNT_RESET", "paper_account", paper_account["id"], {"initial_cash": 100_000.0})
        return portfolio.account_summary(latest_price)

    @router.get("/equity-curve")
    def equity_curve() -> list[dict[str, Any]]:
        return portfolio.equity_curve(latest_price)

    @router.post("/orders", status_code=201)
    def create_order(payload: PaperOrderRequest) -> dict[str, Any]:
        symbol = require_symbol(payload.symbol)
        payload.symbol = symbol
        try:
            return order_service.create_order(payload)
        except Exception as exc:
            raise map_trading_error(exc) from exc

    @router.get("/orders")
    def orders() -> list[dict[str, Any]]:
        return broker.get_orders()

    @router.get("/orders/{order_id}")
    def order_detail(order_id: int) -> dict[str, Any]:
        try:
            return broker.get_order_status(order_id)
        except Exception as exc:
            raise map_trading_error(exc) from exc

    @router.post("/orders/{order_id}/cancel")
    def cancel_order(order_id: int) -> dict[str, Any]:
        try:
            return broker.cancel_order(order_id)
        except Exception as exc:
            raise map_trading_error(exc) from exc

    @router.post("/orders/from-signal", status_code=201)
    def order_from_signal(payload: FromSignalOrderRequest) -> dict[str, Any]:
        symbol = require_symbol(payload.symbol)
        if not payload.user_confirmed:
            raise HTTPException(status_code=400, detail="Sanal emir için kullanıcı onayı gerekir.")
        signal = get_signal(symbol)
        if signal["signal"] == "HOLD" and payload.side is None:
            raise HTTPException(status_code=400, detail="HOLD sinyalinde yönü kullanıcı seçmelidir.")
        side = payload.side or ("BUY" if signal["signal"] == "BUY" else "SELL")
        order_payload = PaperOrderRequest(
            symbol=symbol,
            side=side,
            quantity=payload.quantity,
            order_type=payload.order_type,
            stop_price=payload.stop_price,
            limit_price=payload.limit_price,
            signal_confidence=signal.get("confidence"),
            signal_risk=signal.get("risk"),
            data_quality_score=signal.get("data_quality_score"),
            note="Sinyal kartından manuel onayla oluşturuldu.",
        )
        try:
            return order_service.create_order(order_payload, signal_snapshot=signal)
        except Exception as exc:
            raise map_trading_error(exc) from exc

    @router.get("/positions")
    def positions() -> list[dict[str, Any]]:
        return broker.get_positions()

    @router.get("/positions/{symbol}")
    def position_detail(symbol: str) -> dict[str, Any]:
        symbol = require_symbol(symbol)
        position = position_service.get_position(symbol, latest_price(symbol))
        if position is None:
            raise HTTPException(status_code=404, detail="Sanal pozisyon bulunamadı")
        return position

    @router.get("/performance")
    def performance() -> dict[str, Any]:
        return portfolio.performance(latest_price)

    @router.get("/journal")
    def journal_entries() -> list[dict[str, Any]]:
        return journal.list_entries()

    @router.post("/journal", status_code=201)
    def create_journal_entry(payload: JournalCreate) -> dict[str, Any]:
        require_symbol(payload.symbol)
        return journal.create_entry(payload)

    @router.put("/journal/{journal_id}")
    def update_journal_entry(journal_id: int, payload: JournalUpdate) -> dict[str, Any]:
        try:
            return journal.update_entry(journal_id, payload)
        except Exception as exc:
            raise map_trading_error(exc) from exc

    @router.delete("/journal/{journal_id}")
    def delete_journal_entry(journal_id: int) -> dict[str, Any]:
        try:
            return journal.delete_entry(journal_id)
        except Exception as exc:
            raise map_trading_error(exc) from exc

    @router.get("/settings")
    def paper_settings() -> dict[str, Any]:
        settings = get_settings()
        real_placeholder = RealBrokerPlaceholder()
        disabled_message = real_placeholder.disabled_message
        return {
            "paper_trading_enabled": settings.paper_trading_enabled,
            "commission_rate": settings.paper_commission_rate,
            "slippage_rate": settings.paper_slippage_rate,
            "max_position_percent": settings.max_position_percent,
            "max_daily_loss_percent": settings.max_daily_loss_percent,
            "max_open_positions": settings.max_open_positions,
            "min_signal_confidence": settings.min_signal_confidence,
            "block_high_risk_trades": settings.block_high_risk_trades,
            "real_trading_enabled": False,
            "trading_kill_switch": settings.trading_kill_switch,
            "real_broker_status": disabled_message,
        }

    return router
