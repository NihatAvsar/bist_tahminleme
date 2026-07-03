"""Standart OHLCV CSV dosyasını doğrulayıp MySQL'e upsert eder."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.data_providers import get_data_provider
from app.services.csv_import_service import CSVImportService
from app.services.data_quality_service import DataQualityService
from app.services.market_data_ingestion_service import MarketDataIngestionService
from app.services.market_data_repository import SQLAlchemyOHLCVRepository


def main() -> None:
    parser = argparse.ArgumentParser(description="BIST Pusula OHLCV CSV import")
    parser.add_argument("--file", required=True, type=Path)
    parser.add_argument("--symbol", help="CSV'de symbol kolonu yoksa kullanılacak BIST sembolü")
    parser.add_argument("--interval", default="1d")
    args = parser.parse_args()

    if not args.file.exists():
        parser.error(f"Dosya bulunamadı: {args.file}")

    ingestion = MarketDataIngestionService(
        get_data_provider(),
        SQLAlchemyOHLCVRepository(),
        DataQualityService(),
    )
    importer = CSVImportService(ingestion)
    result = importer.import_text(
        args.file.read_text(encoding="utf-8-sig"),
        symbol=args.symbol.upper() if args.symbol else None,
        interval=args.interval,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["failed_rows"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()

