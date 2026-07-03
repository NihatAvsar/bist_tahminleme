"""MySQL şemasını oluşturur ve idempotent demo verisini yükler."""

from datetime import date, datetime

from sqlalchemy import func, select

from app.db.models import (
    Base,
    Indicator,
    OHLCVPrice,
    PaperAccount,
    PortfolioPosition,
    Signal,
    SignalReason,
    Symbol,
    User,
)
from app.db.session import SessionLocal, engine
from app.data_providers.mock_provider import MockDataProvider
from app.services.indicators import calculate_indicators
from app.services.signal_engine import generate_signal


def bootstrap_database() -> None:
    Base.metadata.create_all(bind=engine)
    provider = MockDataProvider()

    with SessionLocal.begin() as session:
        user = session.scalar(select(User).where(User.email == "demo@bistpusula.local"))
        if user is None:
            user = User(email="demo@bistpusula.local", display_name="Demo Kullanıcı")
            session.add(user)
            session.flush()

        for item in provider.get_symbols():
            ticker = item.symbol
            symbol = session.scalar(select(Symbol).where(Symbol.ticker == ticker))
            if symbol is None:
                symbol = Symbol(
                    ticker=ticker,
                    name=item.name,
                    sector=item.sector,
                    market=item.market,
                    currency=item.currency,
                    is_active=item.is_active,
                )
                session.add(symbol)
                session.flush()

            price_count = session.scalar(
                select(func.count()).select_from(OHLCVPrice).where(OHLCVPrice.symbol == ticker)
            )
            response = provider.get_ohlcv(ticker)
            rows = response.data
            if not price_count:
                session.add_all(
                    [
                        OHLCVPrice(
                            symbol=ticker,
                            interval=response.interval,
                            timestamp=row.timestamp,
                            open=row.open,
                            high=row.high,
                            low=row.low,
                            close=row.close,
                            volume=row.volume,
                            source=response.source,
                        )
                        for row in rows
                    ]
                )

            indicator_count = session.scalar(
                select(func.count()).select_from(Indicator).where(Indicator.symbol_id == symbol.id)
            )
            if not indicator_count:
                analysis_rows = [
                    {
                        "time": row.timestamp.date().isoformat(),
                        "open": row.open,
                        "high": row.high,
                        "low": row.low,
                        "close": row.close,
                        "volume": row.volume,
                    }
                    for row in rows
                ]
                latest_indicator = calculate_indicators(analysis_rows)[-1]
                session.add(
                    Indicator(
                        symbol_id=symbol.id,
                        trading_date=date.fromisoformat(latest_indicator["time"]),
                        values=latest_indicator,
                    )
                )

            signal_count = session.scalar(
                select(func.count()).select_from(Signal).where(Signal.symbol == ticker)
            )
            if not signal_count:
                result = generate_signal(ticker, analysis_rows)
                signal = Signal(
                    symbol=ticker,
                    timeframe=result["timeframe"],
                    signal=result["signal"],
                    confidence=result["confidence"],
                    risk=result["risk"],
                    rule_score=result["rule_score"],
                    ml_score=result["ml_score"],
                    risk_penalty=result["risk_penalty"],
                    market_regime=result["market_regime"],
                    final_score=result["final_score"],
                    reasons=result["reasons"],
                    warnings=result["warnings"],
                    invalidations=result["invalidations"],
                    data_timestamp=datetime.fromisoformat(result["data_timestamp"]),
                    model_version=result["model_version"],
                    provider_source=result["provider_source"],
                )
                session.add(signal)
                session.flush()
                session.add_all(
                    [SignalReason(signal_id=signal.id, reason=reason) for reason in result["reasons"]]
                )

        paper_account = session.scalar(
            select(PaperAccount).where(PaperAccount.user_id == user.id)
        )
        if paper_account is None:
            session.add(PaperAccount(user_id=user.id, cash_balance=250_000))

        portfolio_count = session.scalar(
            select(func.count()).select_from(PortfolioPosition).where(
                PortfolioPosition.user_id == user.id
            )
        )
        if not portfolio_count:
            session.add_all(
                [
                    PortfolioPosition(
                        user_id=user.id,
                        symbol="THYAO",
                        quantity=120,
                        average_cost=267.40,
                        purchase_date=date(2026, 1, 15),
                        note="Demo pozisyon",
                    ),
                    PortfolioPosition(
                        user_id=user.id,
                        symbol="ASELS",
                        quantity=250,
                        average_cost=76.25,
                        purchase_date=date(2026, 2, 10),
                        note="Demo pozisyon",
                    ),
                    PortfolioPosition(
                        user_id=user.id,
                        symbol="TUPRS",
                        quantity=80,
                        average_cost=169.80,
                        purchase_date=date(2026, 3, 5),
                        note="Demo pozisyon",
                    ),
                ]
            )

    print("MySQL şeması ve demo verisi hazır.")


if __name__ == "__main__":
    bootstrap_database()
