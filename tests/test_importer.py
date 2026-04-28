from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.datafeed.importer import infer_crypto_schema, normalize_uploaded_crypto_data, read_uploaded_file, save_standard_parquet


def test_csv_import_and_field_mapping(tmp_path: Path):
    df = pd.DataFrame(
        {
            "timestamp": pd.date_range("2023-01-01", periods=3, freq="1h", tz="UTC"),
            "o": [1, 2, 3],
            "h": [2, 3, 4],
            "l": [0.5, 1.5, 2.5],
            "c": [1.5, 2.5, 3.5],
            "v": [10, 11, 12],
        }
    )
    csv_path = tmp_path / "data.csv"
    df.to_csv(csv_path, index=False)
    raw = read_uploaded_file(csv_path)
    mapping = infer_crypto_schema(raw)
    assert mapping["datetime"] == "timestamp"
    assert mapping["open"] == "o"
    normalized = normalize_uploaded_crypto_data(raw, mapping)
    assert list(normalized.columns[:6]) == ["datetime", "open", "high", "low", "close", "volume"]
    out = save_standard_parquet(normalized, "binance", "futures_um", "BTCUSDT", "1h", data_root=tmp_path / "processed")
    assert out.exists()
