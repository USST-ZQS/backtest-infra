from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.strategies import STRATEGY_REGISTRY, STRATEGY_SCHEMAS


def test_registered_strategies_have_schema():
    assert set(STRATEGY_REGISTRY).issubset(set(STRATEGY_SCHEMAS))
    assert STRATEGY_SCHEMAS["sma_cross"].defaults()["fast_period"] == 20
    assert "bollinger_mean_reversion" in STRATEGY_SCHEMAS
    assert "crypto_rotation" in STRATEGY_SCHEMAS
