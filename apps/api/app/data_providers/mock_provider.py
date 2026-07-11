import csv
import math
import random
from datetime import date, datetime, time, timedelta
from pathlib import Path

from .base import DataProvider
from .exceptions import SymbolNotFoundError
from .schemas import (
    Financials,
    LatestQuote,
    MarketIndex,
    MarketMover,
    MarketOverview,
    NewsItem,
    OHLCVBar,
    OHLCVResponse,
    SymbolProfile,
)
from .timezone import ensure_market_timezone, now_market_time


class MockDataProvider(DataProvider):
    """Deterministik geliştirme verisi; gerçek veya lisanslı piyasa verisi değildir."""

    provider_name = "mock"
    is_delayed = True
    delay_minutes = 15

    def __init__(self, symbol_catalog_path: str | Path | None = None) -> None:
        api_root = Path(__file__).resolve().parents[2]
        self.catalog_path = Path(symbol_catalog_path) if symbol_catalog_path else api_root / "data" / "bist_symbols.csv"
        self._catalog = self._load_catalog()
        self._series = {
            profile.symbol: self._generate_series(
                profile.symbol,
                float(metadata["base_price"]),
                index,
            )
            for index, (profile, metadata) in enumerate(self._catalog)
        }

    def _load_catalog(self) -> list[tuple[SymbolProfile, dict[str, str]]]:
        with self.catalog_path.open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        return [
            (
                SymbolProfile(
                    symbol=row["symbol"].strip().upper(),
                    name=row["name"].strip(),
                    market=row.get("market", "BIST").strip(),
                    sector=row.get("sector", "Bilinmiyor").strip(),
                    currency=row.get("currency", "TRY").strip(),
                    is_active=row.get("is_active", "true").lower() in {"true", "1", "yes"},
                    provider=self.provider_name,
                ),
                row,
            )
            for row in rows
        ]

    @staticmethod
    def _generate_series(symbol: str, target: float, index: int) -> list[OHLCVBar]:
        rng = random.Random(f"bist-pusula-{symbol}")
        points: list[OHLCVBar] = []
        current = target * 0.72
        day = date.today() - timedelta(days=520)
        trading_index = 0
        while day <= date.today():
            if day.weekday() < 5:
                cycle = math.sin(trading_index / 17 + index) * 0.007
                drift = 0.0011 + (index % 3 - 1) * 0.00015
                shock = rng.gauss(0, 0.012)
                open_price = current
                close = max(1, open_price * (1 + drift + cycle + shock))
                spread = abs(rng.gauss(0.009, 0.004))
                points.append(
                    OHLCVBar(
                        timestamp=ensure_market_timezone(datetime.combine(day, time.min)),
                        open=round(open_price, 2),
                        high=round(max(open_price, close) * (1 + spread), 2),
                        low=round(min(open_price, close) * (1 - spread), 2),
                        close=round(close, 2),
                        volume=int((1_400_000 + index * 180_000) * (1 + abs(shock) * 14 + rng.random())),
                    )
                )
                current = close
                trading_index += 1
            day += timedelta(days=1)

        scale = target / points[-1].close
        return [
            point.model_copy(
                update={
                    "timestamp": ensure_market_timezone(point.timestamp),
                    "open": round(point.open * scale, 2),
                    "high": round(point.high * scale, 2),
                    "low": round(point.low * scale, 2),
                    "close": round(point.close * scale, 2),
                }
            )
            for point in points
        ]

    def get_symbols(self) -> list[SymbolProfile]:
        return [profile.model_copy(deep=True) for profile, _ in self._catalog]

    def get_symbol_profile(self, symbol: str) -> SymbolProfile:
        normalized = symbol.upper()
        match = next((profile for profile, _ in self._catalog if profile.symbol == normalized), None)
        if match is None:
            raise SymbolNotFoundError(f"{normalized} sembolü bulunamadı.")
        return match.model_copy(deep=True)

    def get_ohlcv(
        self,
        symbol: str,
        interval: str = "1d",
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> OHLCVResponse:
        profile = self.get_symbol_profile(symbol)
        data = self._series[profile.symbol]
        if start_date:
            data = [row for row in data if row.timestamp.date() >= start_date]
        if end_date:
            data = [row for row in data if row.timestamp.date() <= end_date]
        return OHLCVResponse(
            symbol=profile.symbol,
            interval=interval.lower(),
            data=data,
            source=self.provider_name,
            is_delayed=self.is_delayed,
            currency=profile.currency,
            provider=self.provider_name,
            delay_minutes=self.delay_minutes,
            data_timestamp=data[-1].timestamp if data else None,
        )

    def get_latest_quote(self, symbol: str) -> LatestQuote:
        response = self.get_ohlcv(symbol)
        latest, previous = response.data[-1], response.data[-2]
        change = latest.close - previous.close
        return LatestQuote(
            symbol=response.symbol,
            price=latest.close,
            change=round(change, 2),
            change_percent=round(change / previous.close * 100, 2),
            volume=latest.volume,
            timestamp=now_market_time(),
            is_delayed=self.is_delayed,
            source=self.provider_name,
            provider=self.provider_name,
            delay_minutes=self.delay_minutes,
            data_timestamp=latest.timestamp,
            bid=round(latest.close * 0.9995, 2),
            ask=round(latest.close * 1.0005, 2),
            currency=response.currency,
        )

    def get_market_overview(self) -> MarketOverview:
        items = []
        for profile in self.get_symbols():
            if not profile.is_active:
                continue
            quote = self.get_latest_quote(profile.symbol)
            items.append(
                MarketMover(
                    symbol=profile.symbol,
                    name=profile.name,
                    sector=profile.sector,
                    price=quote.price,
                    change_percent=quote.change_percent,
                    volume=quote.volume,
                )
            )
        sorted_change = sorted(items, key=lambda item: item.change_percent, reverse=True)
        average_change = sum(item.change_percent for item in items) / len(items)
        return MarketOverview(
            index=MarketIndex(
                value=round(10_742.18 * (1 + average_change / 100), 2),
                change_percent=round(average_change, 2),
                status="Pozitif" if average_change > 0.25 else "Negatif" if average_change < -0.25 else "Dengeli",
            ),
            market_risk="YÜKSEK" if average_change < -1 else "ORTA" if abs(average_change) > 0.45 else "DÜŞÜK",
            advancers=sum(item.change_percent > 0 for item in items),
            decliners=sum(item.change_percent < 0 for item in items),
            top_gainers=sorted_change[:4],
            top_losers=list(reversed(sorted_change[-4:])),
            volume_leaders=sorted(items, key=lambda item: item.volume, reverse=True)[:4],
            updated_at=now_market_time(),
            source=self.provider_name,
            is_delayed=self.is_delayed,
            data_note="Gecikmeli deterministik gelistirme/test verisi",
            provider=self.provider_name,
            delay_minutes=self.delay_minutes,
            data_timestamp=now_market_time(),
        )

    def get_financials(self, symbol: str) -> Financials:
        profile = self.get_symbol_profile(symbol)
        seed = sum(ord(char) for char in profile.symbol)
        return Financials(
            symbol=profile.symbol,
            metrics={
                "market_cap_billion": round(75 + seed % 530, 1),
                "pe_ratio": round(5.2 + seed % 140 / 10, 1),
                "pb_ratio": round(0.8 + seed % 35 / 10, 1),
                "dividend_yield": round(seed % 55 / 10, 1),
            },
            source=self.provider_name,
            is_delayed=self.is_delayed,
            provider=self.provider_name,
            delay_minutes=self.delay_minutes,
            data_timestamp=now_market_time(),
        )

    def get_news(self, symbol: str) -> list[NewsItem]:
        profile = self.get_symbol_profile(symbol)
        return [
            NewsItem(
                title=f"{profile.symbol} için örnek KAP gündemi",
                source="Mock veri",
                published_at=now_market_time(),
                sentiment="neutral",
                provider=self.provider_name,
                is_delayed=self.is_delayed,
                delay_minutes=self.delay_minutes,
            )
        ]
