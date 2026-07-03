# CSV Import

Format:

```csv
symbol,timestamp,open,high,low,close,volume
THYAO,2025-01-02,100.5,103.2,99.8,102.4,12500000
```

API:

```bash
curl -X POST http://localhost:8000/admin/import/ohlcv-csv \
  -F "file=@data/thyao.csv" \
  -F "interval=1d"
```

CLI:

```bash
cd apps/api
python scripts/import_ohlcv_csv.py --file data/thyao.csv --symbol THYAO --interval 1d
```

Import; kolonları ve satırları doğrular, hatalı satırları raporlar ve aynı `(symbol, interval, timestamp)` kaydını update eder. CLI kalıcı MySQL bağlantısı gerektirir.

CSV provider modunda `CSV_DATA_DIR` içinde `symbols.csv` ve `THYAO.csv` gibi sembol dosyaları bulunmalıdır.

