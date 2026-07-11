import logging
from datetime import datetime, timedelta, date
from typing import Any

from pydantic import BaseModel, Field

from app.data_providers.schemas import OHLCVBar
from app.data_providers.timezone import ensure_market_timezone
from app.market.calendar import calendar

logger = logging.getLogger("bist-pusula.data-quality")


class DataQualityResult(BaseModel):
    symbol: str
    checked_rows: int
    valid_rows: int
    invalid_rows: int
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    valid_data: list[OHLCVBar] = Field(default_factory=list, exclude=True)


class DataQualityService:
    def validate(self, symbol: str, rows: list[dict[str, Any] | OHLCVBar]) -> DataQualityResult:
        errors: list[str] = []
        warnings: list[str] = []
        valid: list[OHLCVBar] = []
        timestamps: set[datetime] = set()

        for index, raw in enumerate(rows, start=1):
            payload = raw.model_dump() if isinstance(raw, OHLCVBar) else raw
            
            # Label belirleme
            raw_ts = payload.get("timestamp")
            label = str(raw_ts.date().isoformat() if isinstance(raw_ts, (datetime, date)) else (raw_ts or f"{index}. satır"))

            try:
                # 1. Null / Eksik alan kontrolü
                required = ("timestamp", "open", "high", "low", "close", "volume")
                missing = [field for field in required if payload.get(field) in (None, "")]
                if missing:
                    raise ValueError(f"eksik alan: {', '.join(missing)}")

                # 2. Timestamp timezone-aware olmalı
                timestamp = payload["timestamp"]
                if isinstance(timestamp, str):
                    timestamp = datetime.fromisoformat(timestamp)
                elif isinstance(timestamp, date) and not isinstance(timestamp, datetime):
                    timestamp = datetime.combine(timestamp, datetime.min.time())
                
                # Timezone-aware yap
                timestamp = ensure_market_timezone(timestamp)

                # 3. Fiyatlar ve hacim doğrulaması
                open_price = float(payload["open"])
                high = float(payload["high"])
                low = float(payload["low"])
                close = float(payload["close"])
                volume = int(float(payload["volume"]))

                if close <= 0:
                    raise ValueError("close sıfır veya negatif olamaz")
                if min(open_price, high, low, close) < 0:
                    raise ValueError("fiyatlar negatif olamaz")
                if high < low:
                    raise ValueError("high, low değerinden küçük olamaz")
                if high < max(open_price, close) or low > min(open_price, close):
                    raise ValueError("OHLC fiyat aralığı tutarsız")
                if volume < 0:
                    raise ValueError("volume negatif olamaz")

                # 4. Duplicate timestamp kontrolü
                if timestamp in timestamps:
                    raise ValueError("aynı timestamp için duplicate kayıt")

                timestamps.add(timestamp)
                valid.append(
                    OHLCVBar(
                        timestamp=timestamp,
                        open=open_price,
                        high=high,
                        low=low,
                        close=close,
                        volume=volume,
                    )
                )
            except (ValueError, TypeError, KeyError) as exc:
                errors.append(f"{label} kaydında {exc}.")

        # Sırala
        valid.sort(key=lambda item: item.timestamp)

        # 5. Olağandışı fiyat değişimi ve Eksik işlem günleri kontrolü (MarketCalendar kullanarak)
        for previous, current in zip(valid, valid[1:]):
            # Fiyat değişimi kontrolü (%30)
            if previous.close > 0:
                change = abs(current.close / previous.close - 1)
                if change > 0.30:
                    warnings.append(
                        f"{current.timestamp.date().isoformat()} tarihinde olağandışı fiyat değişimi tespit edildi."
                    )

            # Eksik işlem günleri kontrolü
            prev_date = previous.timestamp.date()
            curr_date = current.timestamp.date()
            if prev_date + timedelta(days=1) < curr_date:
                # Calendar kullanarak aradaki günleri hesapla
                trading_days_between = calendar.get_trading_days(
                    prev_date + timedelta(days=1), 
                    curr_date - timedelta(days=1)
                )
                missing_days = len(trading_days_between)
                if missing_days > 0:
                    warnings.append(
                        f"{prev_date.isoformat()} ile {curr_date.isoformat()} arasında {missing_days} işlem günü eksik."
                    )

        result = DataQualityResult(
            symbol=symbol.upper(),
            checked_rows=len(rows),
            valid_rows=len(valid),
            invalid_rows=len(rows) - len(valid),
            warnings=warnings,
            errors=errors,
            valid_data=valid,
        )
        if errors:
            logger.warning("Data quality errors symbol=%s invalid=%s", symbol, len(errors))
        if warnings:
            logger.warning("Data quality warnings symbol=%s warnings=%s", symbol, len(warnings))
        return result

