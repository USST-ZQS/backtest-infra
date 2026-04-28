from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.engine.perpetual import calculate_funding_payment, calculate_initial_margin, estimate_liquidation_price


def test_perpetual_margin_funding_and_liquidation():
    assert calculate_initial_margin(10000, 5) == 2000
    assert calculate_funding_payment(10000, 0.0001, "long") == -1
    assert calculate_funding_payment(10000, 0.0001, "short") == 1
    assert estimate_liquidation_price(100, 5, "long", 0.005) < 100
    assert estimate_liquidation_price(100, 5, "short", 0.005) > 100
