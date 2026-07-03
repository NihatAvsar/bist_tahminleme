import csv
import io
import logging
from collections import defaultdict

from app.services.market_data_ingestion_service import MarketDataIngestionService

logger = logging.getLogger("bist-pusula.csv-import")

REQUIRED_COLUMNS = {"timestamp", "open", "high", "low", "close", "volume"}


class CSVImportService:
    def __init__(self, ingestion: MarketDataIngestionService) -> None:
        self.ingestion = ingestion

    def import_text(
        self,
        content: str,
        symbol: str | None = None,
        interval: str = "1d",
        source: str = "csv-import",
    ) -> dict:
        reader = csv.DictReader(io.StringIO(content.lstrip("\ufeff")))
        headers = set(reader.fieldnames or [])
        missing = REQUIRED_COLUMNS - headers
        if missing:
            return {
                "successful_rows": 0,
                "failed_rows": 0,
                "inserted": 0,
                "updated": 0,
                "warnings": [],
                "errors": [f"Eksik CSV kolonları: {', '.join(sorted(missing))}"],
            }

        grouped: dict[str, list[dict]] = defaultdict(list)
        parse_errors: list[str] = []
        total_rows = 0
        for index, row in enumerate(reader, start=2):
            total_rows += 1
            row_symbol = (row.get("symbol") or symbol or "").strip().upper()
            if not row_symbol:
                parse_errors.append(f"{index}. satırda symbol eksik.")
                continue
            grouped[row_symbol].append(row)

        results = []
        for row_symbol, rows in grouped.items():
            results.append(
                self.ingestion.upsert_ohlcv_data(
                    row_symbol,
                    interval,
                    source,
                    rows,
                )
            )

        response = {
            "successful_rows": sum(result["valid_rows"] for result in results),
            "failed_rows": len(parse_errors) + sum(result["invalid_rows"] for result in results),
            "inserted": sum(result["inserted"] for result in results),
            "updated": sum(result["updated"] for result in results),
            "warnings": [warning for result in results for warning in result["warnings"]],
            "errors": parse_errors + [error for result in results for error in result["errors"]],
            "symbols": sorted(grouped),
            "total_rows": total_rows,
        }
        logger.info(
            "CSV import completed total=%s success=%s failed=%s inserted=%s updated=%s",
            total_rows,
            response["successful_rows"],
            response["failed_rows"],
            response["inserted"],
            response["updated"],
        )
        return response

