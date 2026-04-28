from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.analyzers.performance import calculate_performance_metrics
from src.analyzers.trade_analyzer import calculate_trade_metrics


def test_performance_analyzer_outputs_metrics():
    equity = pd.DataFrame({"datetime": pd.date_range("2023-01-01", periods=10, freq="1D", tz="UTC"), "equity": [100, 101, 103, 102, 105, 107, 106, 110, 111, 113]})
    metrics = calculate_performance_metrics(equity)
    assert "total_return" in metrics
    assert "max_drawdown" in metrics
    assert "Sharpe Ratio" in metrics


def test_trade_analyzer_outputs_metrics():
    trades = pd.DataFrame({"pnlcomm": [10, -5, 20], "barlen": [2, 3, 4], "commission": [1, 1, 1], "price": [100, 101, 102], "size": [1, -1, 1]})
    metrics = calculate_trade_metrics(trades)
    assert metrics["total_trades"] == 3
    assert metrics["win_rate"] > 0
    assert metrics["profit_factor"] > 0
