"""Demo veri özeti üretir.

MockDataProvider uygulama başlangıcında 10 BIST sembolü ve her biri için
bir yıldan uzun deterministik OHLCV seri oluşturur. Bu betik veri setini
doğrulamak ve ileride kalıcı veritabanı seed işlemine giriş noktası olmak içindir.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.data_providers.mock_provider import MockDataProvider
from app.services.signal_engine import generate_signal


def main() -> None:
    parser = argparse.ArgumentParser(description="BIST Pusula demo verisini doğrula veya MySQL'e yükle.")
    parser.add_argument(
        "--database",
        action="store_true",
        help="MySQL şemasını oluştur ve demo verisini idempotent olarak yükle.",
    )
    args = parser.parse_args()
    if args.database:
        from app.db.bootstrap import bootstrap_database

        bootstrap_database()
        return

    provider = MockDataProvider()
    for item in provider.get_symbols():
        response = provider.get_ohlcv(item.symbol)
        rows = [
            {
                "time": bar.timestamp.date().isoformat(),
                "open": bar.open,
                "high": bar.high,
                "low": bar.low,
                "close": bar.close,
                "volume": bar.volume,
            }
            for bar in response.data
        ]
        signal = generate_signal(item.symbol, rows)
        print(f"{item.symbol}: {len(rows)} fiyat, sinyal={signal['signal']}")


if __name__ == "__main__":
    main()
