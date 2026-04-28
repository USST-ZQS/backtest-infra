from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.datafeed.validators import build_data_quality_report, detect_missing_bars, validate_ohlc_logic


def test_validator_detects_missing_bars_and_ohlc_errors():
    df = pd.DataFrame(
        {
            "datetime": pd.to_datetime(["2023-01-01 00:00", "2023-01-01 02:00"], utc=True),
            "open": [100, 100],
            "high": [90, 120],
            "low": [80, 95],
            "close": [95, 110],
            "volume": [1, 2],
        }
    )
    assert len(detect_missing_bars(df, "1h")) == 1
    assert len(validate_ohlc_logic(df)) == 1
    report = build_data_quality_report(df, "1h")
    assert report["missing_bars_count"] == 1
    assert report["ohlc_error_count"] == 1
