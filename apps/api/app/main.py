from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import DISCLAIMER, get_settings
from app.analysis.support_resistance import calculate_support_resistance
from app.backtesting.engine import ProfessionalBacktestEngine
from app.data_providers import get_data_provider
from app.data_providers.exceptions import DataProviderError, SymbolNotFoundError
from app.schemas import BacktestCompareRequest, BacktestRequest, PaperOrderCreate, PortfolioCreate, PortfolioUpdate, WatchlistCreate, normalize_symbol
from app.services.analysis_service import AnalysisService
from app.services.cache_service import get_cache_backend
from app.services.csv_import_service import CSVImportService
from app.services.data_quality_service import DataQualityService
from app.services.market_data_ingestion_service import MarketDataIngestionService
from app.services.market_data_repository import ResilientOHLCVRepository
from app.services.market_data_service import MarketDataService
from app.services.scheduler_service import SchedulerService
from app.services.indicators import support_resistance
from app.services.symbol_repository import ResilientSymbolRepository
from app.state import audit_logs, paper_account, paper_orders, paper_positions, portfolio, watchlist

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("bist-pusula")
settings = get_settings()
provider = get_data_provider()
cache = get_cache_backend()
ohlcv_repository = ResilientOHLCVRepository()
symbol_repository = ResilientSymbolRepository()
market_data = MarketDataService(provider, cache, ohlcv_repository, symbol_repository)
analysis = AnalysisService(market_data, cache)
quality_service = DataQualityService()
ingestion = MarketDataIngestionService(
    provider,
    ohlcv_repository,
    quality_service,
    market_data,
)
csv_import = CSVImportService(ingestion)
scheduler = SchedulerService(ingestion, market_data, analysis)
backtest_engine = ProfessionalBacktestEngine()

app = FastAPI(
    title=settings.app_name,
    version="0.3.0",
    description="Borsa İstanbul için eğitim ve analiz amaçlı demo API.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    details = [
        {
            "field": ".".join(str(part) for part in error["loc"]),
            "message": error["msg"],
            "type": error["type"],
        }
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Gönderilen bilgiler doğrulanamadı.",
                "details": details,
            }
        },
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": f"HTTP_{exc.status_code}",
                "message": str(exc.detail),
            }
        },
    )


@app.exception_handler(SymbolNotFoundError)
async def symbol_not_found_handler(_: Request, exc: SymbolNotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={"error": {"code": "SYMBOL_NOT_FOUND", "message": str(exc)}},
    )


@app.exception_handler(DataProviderError)
async def provider_error_handler(_: Request, exc: DataProviderError) -> JSONResponse:
    logger.warning("Data provider error: %s", exc)
    return JSONResponse(
        status_code=503,
        content={"error": {"code": "DATA_PROVIDER_ERROR", "message": str(exc)}},
    )


@app.exception_handler(Exception)
async def unexpected_handler(_: Request, exc: Exception) -> JSONResponse:
    logger.exception("Beklenmeyen API hatası")
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "Beklenmeyen bir sunucu hatası oluştu.",
            }
        },
    )


def require_symbol(symbol: str) -> str:
    try:
        normalized = normalize_symbol(symbol)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        market_data.get_symbol_profile(normalized)
    except SymbolNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return normalized


def parse_symbol(symbol: str) -> str:
    try:
        return normalize_symbol(symbol)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": "0.3.0",
        "data_provider": provider.provider_name,
        "data_is_delayed": provider.is_delayed,
        "real_trading": "disabled",
    }


@app.get("/symbols")
def symbols() -> list[dict[str, Any]]:
    return [item.model_dump(mode="json") for item in market_data.get_symbols()]


@app.get("/symbols/search")
def search_symbols(q: str = Query(min_length=1, max_length=80)) -> list[dict[str, Any]]:
    return [item.model_dump(mode="json") for item in market_data.search_symbols(q)]


@app.get("/symbols/{symbol}")
def symbol_profile(symbol: str) -> dict[str, Any]:
    normalized = require_symbol(symbol)
    return market_data.get_symbol_profile(normalized).model_dump(mode="json")


# MVP'de auth yoktur; production öncesinde admin rolü zorunlu hale getirilmelidir.
@app.post("/admin/symbols/sync")
def sync_symbols() -> dict[str, Any]:
    return ingestion.sync_symbols()


@app.get("/market/overview")
def market_overview() -> dict[str, Any]:
    overview = market_data.get_market_overview().model_dump(mode="json")
    items = []
    for profile in market_data.get_symbols(active_only=True):
        quote = market_data.get_latest_quote(profile.symbol)
        signal = analysis.get_signal(profile.symbol)
        items.append(
            {
                **profile.model_dump(mode="json"),
                **quote.model_dump(mode="json"),
                "signal": signal["signal"],
                "confidence": signal["confidence"],
                "risk": signal["risk"],
            }
        )
    lookup = {item["symbol"]: item for item in items}
    for key in ("top_gainers", "top_losers", "volume_leaders"):
        overview[key] = [lookup.get(item["symbol"], item) for item in overview[key]]
    overview.update(
        signals=sorted(items, key=lambda item: item["confidence"], reverse=True)[:6],
        disclaimer=DISCLAIMER,
    )
    return overview


@app.get("/stocks/{symbol}")
def stock_detail(symbol: str) -> dict[str, Any]:
    symbol = require_symbol(symbol)
    rows = market_data.analysis_rows(symbol)
    quote = market_data.get_latest_quote(symbol)
    profile = market_data.get_symbol_profile(symbol)
    advanced_levels = calculate_support_resistance(symbol, rows)
    return {
        **profile.model_dump(mode="json"),
        **quote.model_dump(mode="json"),
        "financials": market_data.get_financials(symbol).metrics,
        "news": [item.model_dump(mode="json") for item in market_data.get_news(symbol)],
        "levels": {
            **support_resistance(rows),
            **advanced_levels.model_dump(mode="json"),
        },
        "signal": analysis.get_signal(symbol),
        "data_source": {
            "source": quote.source,
            "is_delayed": quote.is_delayed,
            "updated_at": quote.timestamp.isoformat(),
            "warning": "Mock, CSV veya karma veriler gerçek piyasa verisi değildir." if quote.source in {"mock", "csv", "mixed", "csv-import"} else None,
        },
    }


@app.get("/stocks/{symbol}/support-resistance")
def stock_support_resistance(symbol: str) -> dict[str, Any]:
    normalized = require_symbol(symbol)
    return calculate_support_resistance(
        normalized,
        market_data.analysis_rows(normalized),
    ).model_dump(mode="json")


@app.get("/stocks/{symbol}/ohlcv")
def stock_ohlcv(
    symbol: str,
    limit: int = Query(default=180, ge=20, le=520),
    interval: str = Query(default="1d", pattern=r"^[0-9]+[mhdw]$"),
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict[str, Any]:
    symbol = require_symbol(symbol)
    if start_date and end_date and start_date >= end_date:
        raise HTTPException(status_code=400, detail="Başlangıç tarihi bitiş tarihinden önce olmalıdır.")
    response = market_data.get_ohlcv(symbol, interval, start_date, end_date)
    return response.model_copy(update={"data": response.data[-limit:]}).model_dump(mode="json")


@app.get("/stocks/{symbol}/indicators")
def stock_indicators(symbol: str, limit: int = Query(default=180, ge=1, le=520)) -> list[dict[str, Any]]:
    symbol = require_symbol(symbol)
    return analysis.get_indicators(symbol)[-limit:]


@app.get("/stocks/{symbol}/signal")
def stock_signal(symbol: str) -> dict[str, Any]:
    symbol = require_symbol(symbol)
    signal = analysis.get_signal(symbol)
    logger.info("Sinyal üretildi symbol=%s signal=%s confidence=%s", symbol, signal["signal"], signal["confidence"])
    return signal


@app.get("/signals/latest")
def latest_signals() -> list[dict[str, Any]]:
    result = []
    for item in market_data.get_symbols(active_only=True):
        symbol = item.symbol
        result.append(
            {
                **item.model_dump(mode="json"),
                **market_data.get_latest_quote(symbol).model_dump(mode="json"),
                **analysis.get_signal(symbol),
            }
        )
    return sorted(result, key=lambda item: item["confidence"], reverse=True)


@app.get("/signals/history")
def signal_history(
    symbol: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[dict[str, Any]]:
    normalized = parse_symbol(symbol) if symbol else None
    return analysis.signal_history(normalized, limit)


@app.get("/signals/top-buy")
def top_buy_signals(limit: int = Query(default=10, ge=1, le=50)) -> list[dict[str, Any]]:
    return [item for item in latest_signals() if item["signal"] == "BUY"][:limit]


@app.get("/signals/top-sell")
def top_sell_signals(limit: int = Query(default=10, ge=1, le=50)) -> list[dict[str, Any]]:
    return [item for item in latest_signals() if item["signal"] == "SELL"][:limit]


@app.get("/signals/high-confidence")
def high_confidence_signals(
    threshold: float = Query(default=0.7, ge=0.5, le=0.95),
) -> list[dict[str, Any]]:
    return [item for item in latest_signals() if item["confidence"] >= threshold]


@app.post("/signals/generate/{symbol}")
def generate_symbol_signal(symbol: str) -> dict[str, Any]:
    normalized = require_symbol(symbol)
    market_data.invalidate_symbol(normalized)
    return analysis.get_signal(normalized, force=True)


@app.post("/signals/generate-all")
def generate_all_signals() -> dict[str, Any]:
    results = [
        analysis.get_signal(profile.symbol, force=True)
        for profile in market_data.get_symbols(active_only=True)
    ]
    return {
        "generated": len(results),
        "results": results,
        "disclaimer": "Bu çıktılar yatırım tavsiyesi değildir.",
    }


@app.post("/backtest")
def backtest(payload: BacktestRequest) -> dict[str, Any]:
    symbol = require_symbol(payload.symbol)
    rows = market_data.analysis_rows(
        symbol,
        start_date=payload.start_date,
        end_date=payload.end_date,
    )
    if len(rows) < 220:
        raise HTTPException(status_code=400, detail="Backtest için en az 220 işlem günü gerekir")
    return backtest_engine.run(
        symbol,
        rows,
        initial_cash=payload.initial_cash,
        commission_rate=payload.commission_rate,
        slippage_rate=payload.slippage_rate,
        stop_loss_percent=payload.stop_loss_percent,
        take_profit_percent=payload.take_profit_percent,
        max_position_percent=payload.max_position_percent,
        strategy_type=payload.strategy_type,
        timeframe=payload.timeframe,
    )


@app.post("/backtest/compare")
def compare_backtests(payload: BacktestCompareRequest) -> dict[str, Any]:
    symbol = require_symbol(payload.symbol)
    rows = market_data.analysis_rows(
        symbol,
        start_date=payload.start_date,
        end_date=payload.end_date,
    )
    if len(rows) < 220:
        raise HTTPException(status_code=400, detail="Karşılaştırma için en az 220 işlem günü gerekir")
    return backtest_engine.compare(
        symbol,
        rows,
        strategies=list(dict.fromkeys(payload.strategies)),
        initial_cash=payload.initial_cash,
        commission_rate=payload.commission_rate,
        slippage_rate=payload.slippage_rate,
        stop_loss_percent=payload.stop_loss_percent,
        take_profit_percent=payload.take_profit_percent,
        max_position_percent=payload.max_position_percent,
        timeframe=payload.timeframe,
    )


@app.get("/watchlist")
def get_watchlist() -> list[dict[str, Any]]:
    return [
        {
            **item,
            **market_data.get_latest_quote(item["symbol"]).model_dump(mode="json"),
            "model_signal": analysis.get_signal(item["symbol"])["signal"],
        }
        for item in watchlist
    ]


@app.post("/watchlist", status_code=201)
def add_watchlist(payload: WatchlistCreate) -> dict[str, Any]:
    require_symbol(payload.symbol)
    if any(item["symbol"] == payload.symbol for item in watchlist):
        raise HTTPException(status_code=409, detail="Sembol takip listesinde zaten var")
    item = payload.model_dump()
    watchlist.append(item)
    return item


@app.delete("/watchlist/{symbol}")
def delete_watchlist(symbol: str) -> dict[str, str]:
    symbol = parse_symbol(symbol)
    index = next((i for i, item in enumerate(watchlist) if item["symbol"] == symbol), None)
    if index is None:
        raise HTTPException(status_code=404, detail="Takip kaydı bulunamadı")
    watchlist.pop(index)
    return {"status": "deleted", "symbol": symbol}


def portfolio_item(item: dict[str, Any]) -> dict[str, Any]:
    quote = market_data.get_latest_quote(item["symbol"])
    current_value = quote.price * item["quantity"]
    cost = item["average_cost"] * item["quantity"]
    return {
        **item,
        "current_price": quote.price,
        "current_value": round(current_value, 2),
        "profit_loss": round(current_value - cost, 2),
        "return_percent": round((current_value / cost - 1) * 100, 2),
        "signal": analysis.get_signal(item["symbol"])["signal"],
    }


@app.get("/portfolio")
def get_portfolio() -> dict[str, Any]:
    positions = [portfolio_item(item) for item in portfolio]
    total = sum(item["current_value"] for item in positions)
    return {
        "total_value": round(total, 2),
        "total_cost": round(sum(item["average_cost"] * item["quantity"] for item in portfolio), 2),
        "day_change": round(sum(market_data.get_latest_quote(item["symbol"]).change * item["quantity"] for item in portfolio), 2),
        "positions": [{**item, "weight": round(item["current_value"] / total * 100, 1) if total else 0} for item in positions],
        "concentration_risk": "YÜKSEK" if any(item["current_value"] / total > 0.5 for item in positions) else "ORTA",
        "disclaimer": DISCLAIMER,
    }


@app.post("/portfolio/positions", status_code=201)
def add_portfolio_position(payload: PortfolioCreate) -> dict[str, Any]:
    require_symbol(payload.symbol)
    item = {"id": max((row["id"] for row in portfolio), default=0) + 1, **payload.model_dump(mode="json")}
    portfolio.append(item)
    return portfolio_item(item)


@app.put("/portfolio/positions/{position_id}")
def update_portfolio_position(position_id: int, payload: PortfolioUpdate) -> dict[str, Any]:
    item = next((row for row in portfolio if row["id"] == position_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Pozisyon bulunamadı")
    item.update(payload.model_dump())
    return portfolio_item(item)


@app.delete("/portfolio/positions/{position_id}")
def delete_portfolio_position(position_id: int) -> dict[str, Any]:
    index = next((i for i, row in enumerate(portfolio) if row["id"] == position_id), None)
    if index is None:
        raise HTTPException(status_code=404, detail="Pozisyon bulunamadı")
    portfolio.pop(index)
    return {"status": "deleted", "id": position_id}


@app.get("/paper-trading/account")
def get_paper_account() -> dict[str, Any]:
    positions_value = sum(position["quantity"] * market_data.get_latest_quote(symbol).price for symbol, position in paper_positions.items())
    equity = paper_account["cash_balance"] + positions_value
    return {
        **paper_account,
        "positions_value": round(positions_value, 2),
        "total_equity": round(equity, 2),
        "profit_loss": round(equity - paper_account["initial_balance"], 2),
        "real_trading_enabled": False,
    }


@app.post("/paper-trading/orders", status_code=201)
def create_paper_order(payload: PaperOrderCreate) -> dict[str, Any]:
    symbol = require_symbol(payload.symbol)
    price = market_data.get_latest_quote(symbol).price
    gross = price * payload.quantity
    if payload.side == "BUY" and gross > paper_account["cash_balance"]:
        raise HTTPException(status_code=400, detail="Sanal bakiye yetersiz")
    current = paper_positions.get(symbol, {"symbol": symbol, "quantity": 0, "average_cost": 0.0})
    if payload.side == "SELL" and payload.quantity > current["quantity"]:
        raise HTTPException(status_code=400, detail="Satılabilir sanal pozisyon yetersiz")
    if payload.side == "BUY":
        new_quantity = current["quantity"] + payload.quantity
        current["average_cost"] = (current["average_cost"] * current["quantity"] + gross) / new_quantity
        current["quantity"] = new_quantity
        paper_account["cash_balance"] -= gross
        paper_positions[symbol] = current
    else:
        current["quantity"] -= payload.quantity
        paper_account["cash_balance"] += gross
        if current["quantity"] == 0:
            paper_positions.pop(symbol)
    order = {
        "id": len(paper_orders) + 1,
        **payload.model_dump(),
        "fill_price": price,
        "status": "FILLED",
        "created_at": datetime.now().isoformat(),
        "environment": "PAPER",
    }
    paper_orders.insert(0, order)
    audit_logs.append({"action": "PAPER_ORDER_FILLED", "details": order, "created_at": datetime.now().isoformat()})
    return order


@app.get("/paper-trading/orders")
def get_paper_orders() -> list[dict[str, Any]]:
    return paper_orders


@app.get("/paper-trading/positions")
def get_paper_positions() -> list[dict[str, Any]]:
    result = []
    for symbol, position in paper_positions.items():
        price = market_data.get_latest_quote(symbol).price
        result.append(
            {
                **position,
                "current_price": price,
                "market_value": round(position["quantity"] * price, 2),
                "profit_loss": round(position["quantity"] * (price - position["average_cost"]), 2),
            }
        )
    return result


# Admin endpointleri MVP'de auth'suzdur; production öncesinde admin rolü ve audit zorunludur.
@app.post("/admin/import/ohlcv-csv")
async def import_ohlcv_csv(
    file: UploadFile = File(...),
    symbol: str | None = Form(default=None),
    interval: str = Form(default="1d"),
) -> dict[str, Any]:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Yalnızca .csv dosyası yüklenebilir.")
    try:
        content = (await file.read()).decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="CSV dosyası UTF-8 olmalıdır.") from exc
    normalized = parse_symbol(symbol) if symbol else None
    return csv_import.import_text(content, normalized, interval)


@app.post("/admin/jobs/sync-market-data")
def run_sync_market_data(interval: str = Query(default="1d", pattern=r"^[0-9]+[mhdw]$")) -> dict[str, Any]:
    return scheduler.sync_market_data(interval)


@app.post("/admin/jobs/recalculate-indicators")
def run_recalculate_indicators() -> dict[str, Any]:
    return scheduler.recalculate_indicators()


@app.post("/admin/jobs/generate-signals")
def run_generate_signals() -> dict[str, Any]:
    return scheduler.generate_signals()
