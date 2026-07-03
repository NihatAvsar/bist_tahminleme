import math
from datetime import date, timedelta


def trending_rows(
    count: int = 240,
    start_price: float = 100,
    daily_drift: float = 0.0015,
    oscillation: float = 2,
) -> list[dict]:
    rows = []
    current = start_price
    start = date(2025, 1, 1)
    for index in range(count):
        open_price = current
        close = open_price * (1 + daily_drift) + math.sin(index / 5) * oscillation * 0.05
        rows.append(
            {
                "time": (start + timedelta(days=index)).isoformat(),
                "open": round(open_price, 4),
                "high": round(max(open_price, close) + 1.2, 4),
                "low": round(min(open_price, close) - 1.2, 4),
                "close": round(close, 4),
                "volume": 1_000_000 + index * 2_000,
            }
        )
        current = close
    return rows

