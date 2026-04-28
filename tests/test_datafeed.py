from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.datafeed.crypto_pandas_feed import CryptoPandasData
from src.datafeed.parquet_loader import ParquetDataLoader, to_backtrader_frame
from src.settings import ensure_backtrader_on_path

ensure_backtrader_on_path()

import backtrader as bt


def _sample_df(with_optional: bool = True) -> pd.DataFrame:
    dt = pd.date_range("2023-01-01", periods=120, freq="1h", tz="UTC")
    close = 100 + np.cumsum(np.sin(np.arange(len(dt)) / 5) + 0.1)
    df = pd.DataFrame(
        {
            "datetime": dt,
            "open": close,
            "high": close * 1.01,
            "low": close * 0.99,
            "close": close,
            "volume": np.linspace(10, 20, len(dt)),
        }
    )
    if with_optional:
        df["funding_rate"] = -0.00001
        df["open_interest"] = np.linspace(1000, 1200, len(dt))
        df["basis_rate"] = 0.0002
        df["return_20"] = df["close"].pct_change(20).fillna(0.0)
        df["volatility_20"] = df["close"].pct_change().rolling(20).std().fillna(0.0)
        df["volume_ma_20"] = df["volume"].rolling(20).mean().bfill()
    return df


def _write_dataset(root: Path, df: pd.DataFrame) -> Path:
    path = root / "exchange=binance" / "market=futures_um" / "symbol=BTCUSDT" / "interval=1h" / "dataset.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)
    return path


def test_parquet_loader_reads_and_normalizes(tmp_path: Path):
    df = _sample_df()
    df = pd.concat([df.iloc[[5]], df], ignore_index=True)
    _write_dataset(tmp_path, df)
    loaded = ParquetDataLoader(tmp_path).load_symbol_data(start_date="2023-01-02", end_date="2023-01-03")
    assert loaded["datetime"].is_monotonic_increasing
    assert loaded["datetime"].duplicated().sum() == 0
    assert loaded["open"].dtype == "float64"
    assert loaded["datetime"].dt.tz is not None


def test_crypto_pandas_data_exposes_extended_fields():
    class CaptureStrategy(bt.Strategy):
        def __init__(self):
            self.values = []

        def next(self):
            self.values.append((float(self.data.funding_rate[0]), float(self.data.open_interest[0]), float(self.data.basis_rate[0])))

    cerebro = bt.Cerebro(stdstats=False)
    cerebro.adddata(CryptoPandasData(dataname=to_backtrader_frame(_sample_df()), name="BTCUSDT"))
    cerebro.addstrategy(CaptureStrategy)
    strategy = cerebro.run(runonce=False)[0]
    assert strategy.values
    assert strategy.values[-1][0] == -0.00001
    assert strategy.values[-1][1] > 0


def test_missing_optional_fields_degrade(tmp_path: Path):
    _write_dataset(tmp_path, _sample_df(with_optional=False))
    df = ParquetDataLoader(tmp_path).load_symbol_data()
    cerebro = bt.Cerebro(stdstats=False)
    cerebro.adddata(CryptoPandasData(dataname=to_backtrader_frame(df), name="BTCUSDT"))
    cerebro.run(runonce=False)
