from __future__ import annotations

import csv
import json
import logging
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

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

logger = logging.getLogger("bist-pusula.data.yahoo")


class YahooDelayedDataProvider(DataProvider):
    """Yahoo Finance uzerinden BIST icin gecikmeli piyasa verisi saglar."""

    provider_name = "yahoo"
    is_delayed = True
    delay_minutes = 15
    _base_url = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}.IS"

    def __init__(self, symbol_catalog_path: str | Path | None = None, timeout: float = 10.0) -> None:
        api_root = Path(__file__).resolve().parents[2]
        self.catalog_path = Path(symbol_catalog_path) if symbol_catalog_path else api_root / "data" / "bist_symbols.csv"
        self.timeout = timeout
        self._catalog = self._load_catalog()

    def _load_catalog(self) -> list[SymbolProfile]:
        with self.catalog_path.open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        return [
            SymbolProfile(
                symbol=row["symbol"].strip().upper(),
                name=row["name"].strip(),
                market=row.get("market", "BIST").strip(),
                sector=row.get("sector", "Bilinmiyor").strip(),
                currency=row.get("currency", "TRY").strip(),
                is_active=row.get("is_active", "true").lower() in {"true", "1", "yes"},
                provider=self.provider_name,
            )
            for row in rows
        ]

    def _chart(self, symbol: str, **params: str | int) -> dict[str, Any]:
        normalized = symbol.upper().replace(".IS", "")
        url = self._base_url.format(symbol=normalized)
        if params:
            url = f"{url}?{urlencode(params)}"
        request = Request(url, headers={"User-Agent": "bist-pusula/0.3"})
        try:
            with urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise DataProviderError(f"Yahoo Finance verisi alinamadi: {normalized}") from exc

        chart = payload.get("chart", {})
        if chart.get("error"):
            raise DataProviderError(f"Yahoo Finance hata dondu: {chart['error']}")
        results = chart.get("result") or []
        if not results:
            raise SymbolNotFoundError(f"{normalized} sembolu Yahoo Finance uzerinde bulunamadi.")
        return results[0]

    @staticmethod
    def _timestamp(value: int | float | None) -> datetime:
        if value is None:
            return now_market_time()
        return ensure_market_timezone(datetime.fromtimestamp(value, tz=UTC))

    def get_symbols(self) -> list[SymbolProfile]:
        return [profile.model_copy(deep=True) for profile in self._catalog]

    def get_symbol_profile(self, symbol: str) -> SymbolProfile:
        normalized = symbol.upper().replace(".IS", "")
        match = next((profile for profile in self._catalog if profile.symbol == normalized), None)
        if match is None:
            raise SymbolNotFoundError(f"{normalized} sembolu bulunamadi.")
        return match.model_copy(deep=True)

    def get_ohlcv(
        self,
        symbol: str,
        interval: str = "1d",
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> OHLCVResponse:
        normalized = symbol.upper().replace(".IS", "")
        profile = self.get_symbol_profile(normalized)
        params: dict[str, str | int] = {"interval": interval.lower()}
        if start_date or end_date:
            start_dt = datetime.combine(start_date or date(2019, 1, 1), datetime.min.time())
            end_dt = datetime.combine(end_date or date.today(), datetime.max.time())
            params["period1"] = int(start_dt.timestamp())
            params["period2"] = int(end_dt.timestamp())
        else:
            normalized_interval = interval.lower()
            if normalized_interval in {"1h", "60m"}:
                # Yahoo intraday verisini en fazla yaklaşık iki yıl sunar.
                params["range"] = "730d"
            elif normalized_interval in {"1wk", "1w"}:
                # Haftalık modelin yeterli geçmiş gözleme sahip olması gerekir.
                params["range"] = "5y"
            else:
                params["range"] = "2y"

        result = self._chart(normalized, **params)
        timestamps = result.get("timestamp") or []
        quote = ((result.get("indicators") or {}).get("quote") or [{}])[0]
        opens = quote.get("open") or []
        highs = quote.get("high") or []
        lows = quote.get("low") or []
        closes = quote.get("close") or []
        volumes = quote.get("volume") or []

        bars: list[OHLCVBar] = []
        for index, ts in enumerate(timestamps):
            values = [
                opens[index] if index < len(opens) else None,
                highs[index] if index < len(highs) else None,
                lows[index] if index < len(lows) else None,
                closes[index] if index < len(closes) else None,
            ]
            if any(value is None for value in values):
                continue
            bars.append(
                OHLCVBar(
                    timestamp=self._timestamp(ts),
                    open=round(float(values[0]), 4),
                    high=round(float(values[1]), 4),
                    low=round(float(values[2]), 4),
                    close=round(float(values[3]), 4),
                    volume=int(volumes[index] or 0) if index < len(volumes) else 0,
                )
            )

        return OHLCVResponse(
            symbol=profile.symbol,
            interval=interval.lower(),
            data=bars,
            source=self.provider_name,
            is_delayed=self.is_delayed,
            currency=profile.currency,
            provider=self.provider_name,
            delay_minutes=self.delay_minutes,
            data_timestamp=bars[-1].timestamp if bars else None,
        )

    def get_latest_quote(self, symbol: str) -> LatestQuote:
        normalized = symbol.upper().replace(".IS", "")
        profile = self.get_symbol_profile(normalized)
        result = self._chart(normalized, range="5d", interval="1d")
        meta = result.get("meta") or {}
        timestamps = result.get("timestamp") or []
        quote = ((result.get("indicators") or {}).get("quote") or [{}])[0]
        closes = [value for value in (quote.get("close") or []) if value is not None]
        volumes = quote.get("volume") or []
        if len(closes) < 2:
            raise DataProviderError(f"{normalized} icin yeterli fiyat verisi yok.")
        price = float(meta.get("regularMarketPrice") or closes[-1])
        previous_close = float(closes[-2])
        change = price - previous_close
        last_timestamp = timestamps[-1] if timestamps else meta.get("regularMarketTime")
        last_volume = volumes[-1] if volumes else meta.get("regularMarketVolume")
        return LatestQuote(
            symbol=profile.symbol,
            price=round(price, 4),
            change=round(change, 4),
            change_percent=round(change / previous_close * 100, 4) if previous_close else 0,
            volume=int(meta.get("regularMarketVolume") or last_volume or 0),
            timestamp=now_market_time(),
            is_delayed=self.is_delayed,
            source=self.provider_name,
            provider=self.provider_name,
            delay_minutes=self.delay_minutes,
            data_timestamp=self._timestamp(meta.get("regularMarketTime") or last_timestamp),
            bid=None,
            ask=None,
            currency=str(meta.get("currency") or profile.currency),
        )

    def get_market_overview(self) -> MarketOverview:
        movers: list[MarketMover] = []
        import concurrent.futures
        
        def fetch_mover(profile):
            if not profile.is_active:
                return None
            try:
                quote = self.get_latest_quote(profile.symbol)
                return MarketMover(
                    symbol=profile.symbol,
                    name=profile.name,
                    sector=profile.sector,
                    price=quote.price,
                    change_percent=quote.change_percent,
                    volume=quote.volume,
                )
            except Exception as exc:
                logger.warning("Yahoo quote atlandi symbol=%s error=%s", profile.symbol, exc)
                return None

        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            for mover in executor.map(fetch_mover, self.get_symbols()[:10]):
                if mover:
                    movers.append(mover)

        if not movers:
            raise DataProviderError("Yahoo Finance piyasa ozeti icin veri donmedi.")

        sorted_change = sorted(movers, key=lambda item: item.change_percent, reverse=True)
        average_change = sum(item.change_percent for item in movers) / len(movers)
        index_quote = None
        try:
            index_result = self._chart("XU100", range="5d", interval="1d")
            meta = index_result.get("meta") or {}
            index_quote = {
                "value": float(meta.get("regularMarketPrice") or 0),
                "change_percent": average_change,
            }
        except DataProviderError:
            index_quote = None

        return MarketOverview(
            index=MarketIndex(
                value=round((index_quote or {}).get("value") or 0, 2),
                change_percent=round((index_quote or {}).get("change_percent") or average_change, 2),
                status="Pozitif" if average_change > 0.25 else "Negatif" if average_change < -0.25 else "Dengeli",
            ),
            market_risk="YUKSEK" if average_change < -1 else "ORTA" if abs(average_change) > 0.45 else "DUSUK",
            advancers=sum(item.change_percent > 0 for item in movers),
            decliners=sum(item.change_percent < 0 for item in movers),
            top_gainers=sorted_change[:4],
            top_losers=list(reversed(sorted_change[-4:])),
            volume_leaders=sorted(movers, key=lambda item: item.volume, reverse=True)[:4],
            updated_at=now_market_time(),
            source=self.provider_name,
            is_delayed=self.is_delayed,
            data_note="Yahoo Finance uzerinden 15 dk gecikmeli BIST verisi",
            provider=self.provider_name,
            delay_minutes=self.delay_minutes,
            data_timestamp=now_market_time(),
        )

    def get_financials(self, symbol: str) -> Financials:
        profile = self.get_symbol_profile(symbol)
        return Financials(
            symbol=profile.symbol,
            metrics={},
            source=self.provider_name,
            is_delayed=self.is_delayed,
            provider=self.provider_name,
            delay_minutes=self.delay_minutes,
            data_timestamp=now_market_time(),
        )

    def get_news(self, symbol: str) -> list[NewsItem]:
        self.get_symbol_profile(symbol)
        return []

    def get_bulk_quotes(self, symbols: list[str]) -> dict[str, LatestQuote]:
        import yfinance as yf
        tickers_str = " ".join(f"{s.upper()}.IS" for s in symbols)
        try:
            data = yf.download(tickers_str, period="5d", interval="1d", group_by="ticker", progress=False, threads=True)
        except Exception as exc:
            logger.warning("yfinance bulk download failed: %s", exc)
            return {}
        
        result = {}
        for sym in symbols:
            normalized = sym.upper()
            yf_sym = f"{normalized}.IS"
            try:
                if len(symbols) == 1:
                    ticker_data = data
                else:
                    ticker_data = data[yf_sym] if yf_sym in data.columns.get_level_values(0) else None
                if ticker_data is None or ticker_data.empty:
                    continue
                closes = ticker_data["Close"].dropna()
                if len(closes) < 2:
                    continue
                price = float(closes.iloc[-1])
                prev_close = float(closes.iloc[-2])
                change = price - prev_close
                volumes = ticker_data["Volume"].dropna()
                volume = int(volumes.iloc[-1]) if len(volumes) > 0 else 0
                result[normalized] = LatestQuote(
                    symbol=normalized,
                    price=round(price, 4),
                    change=round(change, 4),
                    change_percent=round(change / prev_close * 100, 4) if prev_close else 0,
                    volume=volume,
                    timestamp=now_market_time(),
                    is_delayed=self.is_delayed,
                    source=self.provider_name,
                    provider=self.provider_name,
                    delay_minutes=self.delay_minutes,
                    data_timestamp=now_market_time(),
                    bid=None,
                    ask=None,
                    currency="TRY",
                )
            except Exception as exc:
                logger.warning("Bulk quote parse error for %s: %s", normalized, exc)
        return result
