import logging
from datetime import datetime, timedelta
from typing import Any

from pydantic import BaseModel, Field

from app.data_providers.schemas import OHLCVBar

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
            label = str(payload.get("timestamp") or f"{index}. satır")
            try:
                required = ("timestamp", "open", "high", "low", "close", "volume")
                missing = [field for field in required if payload.get(field) in (None, "")]
                if missing:
                    raise ValueError(f"eksik alan: {', '.join(missing)}")
                timestamp = payload["timestamp"]
                if isinstance(timestamp, str):
                    timestamp = datetime.fromisoformat(timestamp)
                open_price = float(payload["open"])
                high = float(payload["high"])
                low = float(payload["low"])
                close = float(payload["close"])
                volume = int(float(payload["volume"]))
                if min(open_price, high, low, close) <= 0:
                    raise ValueError("fiyatlar sıfır veya negatif olamaz")
                if high < low:
                    raise ValueError("high, low değerinden küçük olamaz")
                if high < max(open_price, close) or low > min(open_price, close):
                    raise ValueError("OHLC fiyat aralığı tutarsız")
                if volume < 0:
                    raise ValueError("volume negatif olamaz")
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
            except (ValueError, TypeError) as exc:
                errors.append(f"{label} kaydında {exc}.")

        valid.sort(key=lambda item: item.timestamp)
        for previous, current in zip(valid, valid[1:]):
            change = abs(current.close / previous.close - 1)
            if change > 0.30:
                warnings.append(
                    f"{current.timestamp.date().isoformat()} tarihinde olağandışı fiyat değişimi tespit edildi."
                )
            cursor = previous.timestamp.date() + timedelta(days=1)
            missing_days = 0
            while cursor < current.timestamp.date():
                if cursor.weekday() < 5:
                    missing_days += 1
                cursor += timedelta(days=1)
            if missing_days:
                warnings.append(
                    f"{previous.timestamp.date().isoformat()} ile {current.timestamp.date().isoformat()} arasında {missing_days} işlem günü eksik."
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

