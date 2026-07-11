from datetime import date, datetime, time
from zoneinfo import ZoneInfo
from app.core.config import get_settings

# Europe/Istanbul timezone
ISTANBUL_TZ = ZoneInfo("Europe/Istanbul")

# Resmi Tatiller (BIST Tatil Günleri) - Gelecekte genişletilmek üzere
# Format: "YYYY-MM-DD"
BIST_HOLIDAYS = {
    # 2026 Tatilleri (Örnek)
    "2026-01-01",  # Yılbaşı
    "2026-04-23",  # Ulusal Egemenlik ve Çocuk Bayramı
    "2026-05-01",  # Emek ve Dayanışma Günü
    "2026-05-19",  # Atatürk'ü Anma, Gençlik ve Spor Bayramı
    "2026-07-15",  # Demokrasi ve Milli Birlik Günü
    "2026-08-30",  # Zafer Bayramı
    "2026-10-29",  # Cumhuriyet Bayramı
}


class MarketCalendar:
    """
    Borsa İstanbul işlem takvimi servisi.
    Hafta sonları ve resmi tatilleri hesaba katar.
    """

    def __init__(self, holidays: set[str] | None = None) -> None:
        self.holidays = holidays if holidays is not None else BIST_HOLIDAYS

    def is_trading_day(self, dt: date | datetime) -> bool:
        """
        Verilen tarihin BIST için bir işlem günü olup olmadığını döner.
        """
        # Tarihe dönüştür
        if isinstance(dt, datetime):
            # Istanbul saat dilimine çevir
            if dt.tzinfo is not None:
                dt = dt.astimezone(ISTANBUL_TZ)
            d = dt.date()
        else:
            d = dt

        # Hafta sonu kontrolü
        if d.weekday() >= 5:
            return False

        # Resmi tatil kontrolü
        if d.isoformat() in self.holidays:
            return False

        return True

    def get_trading_days(self, start: date, end: date) -> list[date]:
        """
        Belirtilen iki tarih arasındaki (dahil) tüm işlem günlerini listeler.
        """
        from datetime import timedelta

        trading_days = []
        current = start
        while current <= end:
            if self.is_trading_day(current):
                trading_days.append(current)
            current += timedelta(days=1)
        return trading_days


# Singleton instance
calendar = MarketCalendar()
