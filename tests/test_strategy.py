from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.engine.cerebro_runner import BacktestRunner


def _write_dataset(root: Path) -> None:
    dt = pd.date_range("2023-01-01", periods=220, freq="1h", tz="UTC")
    trend = np.linspace(100, 135, len(dt))
    wave = np.sin(np.arange(len(dt)) / 6) * 4
    close = trend + wave
    df = pd.DataFrame(
        {
            "datetime": dt,
            "open": np.r_[close[0], close[:-1]],
            "high": close * 1.01,
            "low": close * 0.99,
            "close": close,
            "volume": np.linspace(100, 200, len(dt)),
            "funding_rate": np.full(len(dt), -0.00001),
            "open_interest": np.linspace(1000, 1300, len(dt)),
            "basis_rate": np.zeros(len(dt)),
            "return_20": pd.Series(close).pct_change(20).fillna(0.0),
            "volatility_20": pd.Series(close).pct_change().rolling(20).std().fillna(0.0),
            "volume_ma_20": pd.Series(np.linspace(100, 200, len(dt))).rolling(20).mean().bfill(),
        }
    )
    path = root / "exchange=binance" / "market=futures_um" / "symbol=BTCUSDT" / "interval=1h" / "dataset.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)


def test_sma_strategy_runs(tmp_path: Path):
    _write_dataset(tmp_path)
    result = BacktestRunner(data_root=tmp_path, output_root=tmp_path / "reports").run(
        strategy_name="sma_cross",
        strategy_params={"fast_period": 5, "slow_period": 20},
        save=False,
    )
    assert "total_return" in result["metrics"]
    assert len(result["equity_curve"]) > 0
    assert len(result["orders"]) > 0


def test_rsi_strategy_runs(tmp_path: Path):
    _write_dataset(tmp_path)
    result = BacktestRunner(data_root=tmp_path, output_root=tmp_path / "reports").run(
        strategy_name="rsi_mean_reversion",
        strategy_params={"rsi_period": 14, "oversold": 40, "overbought": 60},
        save=False,
    )
    assert "Sharpe Ratio" in result["metrics"]
    assert isinstance(result["trades"], list)
