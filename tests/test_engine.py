from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.engine.cerebro_runner import BacktestRunner
from src.engine.commission import CryptoCommissionInfo


def _write_dataset(root: Path) -> None:
    dt = pd.date_range("2023-01-01", periods=160, freq="1h", tz="UTC")
    close = 100 + np.cumsum(np.sin(np.arange(len(dt)) / 4) + 0.2)
    df = pd.DataFrame(
        {
            "datetime": dt,
            "open": np.r_[close[0], close[:-1]],
            "high": close * 1.01,
            "low": close * 0.99,
            "close": close,
            "volume": 100,
        }
    )
    path = root / "exchange=binance" / "market=futures_um" / "symbol=BTCUSDT" / "interval=1h" / "dataset.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)


def test_report_is_generated(tmp_path: Path):
    _write_dataset(tmp_path)
    result = BacktestRunner(data_root=tmp_path, output_root=tmp_path / "reports").run(
        strategy_name="sma_cross",
        strategy_params={"fast_period": 5, "slow_period": 20},
        save=True,
    )
    assert Path(result["artifacts"]["html"]).exists()
    assert Path(result["artifacts"]["equity_csv"]).exists()


def test_crypto_commission_allows_fractional_size():
    comminfo = CryptoCommissionInfo()
    size = comminfo.getsize(price=60000, cash=20000)
    assert 0.33 < size < 0.34


def test_dashboard_dependencies_import():
    import plotly  # noqa: F401
    import streamlit  # noqa: F401

    app_path = ROOT / "dashboard" / "app.py"
    spec = importlib.util.spec_from_file_location("dashboard_app", app_path)
    assert spec is not None
