import csv
from datetime import date, datetime
from pathlib import Path

from .base import DataProvider
from .exceptions import DataProviderError, SymbolNotFoundError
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


class CSVDataProvider(DataProvider):
    """Geliştirme/test için standart CSV dosyalarını okuyan sağlayıcı."""

    provider_name = "csv"
    is_delayed = True
    delay_minutes = 15

    def __init__(self, data_dir: str | Path, symbol_catalog_path: str | Path | None = None) -> None:
        self.data_dir = Path(data_dir)
        self.catalog_path = Path(symbol_catalog_path) if symbol_catalog_path else self.data_dir / "symbols.csv"
        if not self.data_dir.exists():
            raise DataProviderError(f"CSV veri dizini bulunamadı: {self.data_dir}")

    def get_symbols(self) -> list[SymbolProfile]:
        if self.catalog_path.exists():
            with self.catalog_path.open(encoding="utf-8-sig", newline="") as handle:
                return [
                    SymbolProfile(
                        symbol=row["symbol"].upper(),
                        name=row.get("name") or row["symbol"].upper(),
                        market=row.get("market") or "BIST",
                        sector=row.get("sector") or "Bilinmiyor",
                        currency=row.get("currency") or "TRY",
                        is_active=(row.get("is_active") or "true").lower() in {"true", "1", "yes"},
                        provider=self.provider_name,
                    )
                    for row in csv.DictReader(handle)
                ]
        return [
            SymbolProfile(symbol=path.stem.upper(), name=path.stem.upper(), provider=self.provider_name)
            for path in sorted(self.data_dir.glob("*.csv"))
            if path.name.lower() != "symbols.csv"
        ]

    def get_symbol_profile(self, symbol: str) -> SymbolProfile:
        normalized = symbol.upper()
        profile = next((item for item in self.get_symbols() if item.symbol == normalized), None)
        if profile is None:
            raise SymbolNotFoundError(f"{normalized} sembolü CSV sağlayıcıda bulunamadı.")
        return profile

    def _symbol_file(self, symbol: str) -> Path:
        candidates = [
            self.data_dir / f"{symbol.upper()}.csv",
            self.data_dir / f"{symbol.lower()}.csv",
        ]
        path = next((item for item in candidates if item.exists()), None)
        if path is None:
            raise SymbolNotFoundError(f"{symbol.upper()} için CSV OHLCV dosyası bulunamadı.")
        return path

    def get_ohlcv(
        self,
        symbol: str,
        interval: str = "1d",
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> OHLCVResponse:
        profile = self.get_symbol_profile(symbol)
        with self._symbol_file(profile.symbol).open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        data = [
            OHLCVBar(
                timestamp=ensure_market_timezone(datetime.fromisoformat(row.get("timestamp") or row["time"])),
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                volume=int(float(row["volume"])),
            )
            for row in rows
            if (not row.get("symbol") or row["symbol"].upper() == profile.symbol)
        ]
        if start_date:
            data = [row for row in data if row.timestamp.date() >= start_date]
        if end_date:
            data = [row for row in data if row.timestamp.date() <= end_date]
        data.sort(key=lambda row: row.timestamp)
        return OHLCVResponse(
            symbol=profile.symbol,
            interval=interval.lower(),
            data=data,
            source=self.provider_name,
            is_delayed=True,
            currency=profile.currency,
            provider=self.provider_name,
            delay_minutes=self.delay_minutes,
            data_timestamp=data[-1].timestamp if data else None,
        )

    def get_latest_quote(self, symbol: str) -> LatestQuote:
        response = self.get_ohlcv(symbol)
        if len(response.data) < 2:
            raise DataProviderError("Latest quote için en az iki CSV satırı gerekir.")
        latest, previous = response.data[-1], response.data[-2]
        change = latest.close - previous.close
        return LatestQuote(
            symbol=response.symbol,
            price=latest.close,
            change=round(change, 2),
            change_percent=round(change / previous.close * 100, 2),
            volume=latest.volume,
            timestamp=latest.timestamp,
            is_delayed=True,
            source=self.provider_name,
            provider=self.provider_name,
            delay_minutes=self.delay_minutes,
            data_timestamp=latest.timestamp,
            bid=round(latest.close * 0.9995, 2),
            ask=round(latest.close * 1.0005, 2),
            currency=response.currency,
        )

    def get_market_overview(self) -> MarketOverview:
        movers = []
        for profile in self.get_symbols():
            if not profile.is_active:
                continue
            try:
                quote = self.get_latest_quote(profile.symbol)
            except DataProviderError:
                continue
            movers.append(MarketMover(**profile.model_dump(include={"symbol", "name", "sector"}), price=quote.price, change_percent=quote.change_percent, volume=quote.volume))
        if not movers:
            raise DataProviderError("CSV market overview için geçerli veri bulunamadı.")
        sorted_change = sorted(movers, key=lambda item: item.change_percent, reverse=True)
        average = sum(item.change_percent for item in movers) / len(movers)
        return MarketOverview(
            index=MarketIndex(value=0, change_percent=round(average, 2), status="CSV görünümü"),
            market_risk="ORTA",
            advancers=sum(item.change_percent > 0 for item in movers),
            decliners=sum(item.change_percent < 0 for item in movers),
            top_gainers=sorted_change[:4],
            top_losers=list(reversed(sorted_change[-4:])),
            volume_leaders=sorted(movers, key=lambda item: item.volume, reverse=True)[:4],
            updated_at=datetime.now().replace(microsecond=0),
            source=self.provider_name,
            is_delayed=True,
            data_note="Kullanıcı tarafından yüklenen gecikmeli CSV verisi",
        )

    def get_financials(self, symbol: str) -> Financials:
        profile = self.get_symbol_profile(symbol)
        return Financials(symbol=profile.symbol, source=self.provider_name, metrics={})

    def get_news(self, symbol: str) -> list[NewsItem]:
        self.get_symbol_profile(symbol)
        return []
