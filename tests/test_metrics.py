from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.analyzers.trade_analyzer import calculate_trade_metrics


def test_trade_metrics_use_order_costs_and_exposure():
    trades = pd.DataFrame({"pnlcomm": [10, -5], "barlen": [2, 3], "commission": [1, 1], "price": [100, 101], "size": [1, -1]})
    orders = pd.DataFrame({"commission": [0.5, 0.6], "slippage_cost": [2.0, 3.0], "notional": [1000, 1200]})
    equity = pd.DataFrame({"datetime": pd.date_range("2023-01-01", periods=3, freq="1h"), "BTCUSDT_position": [0, 1, 1], "equity": [1000, 1005, 1010]})
    metrics = calculate_trade_metrics(trades, orders=orders, equity_curve=equity)
    assert metrics["total_commission"] == 1.1
    assert metrics["estimated_slippage_cost"] == 5.0
    assert metrics["turnover"] == 2200
    assert metrics["exposure_time"] > 0
