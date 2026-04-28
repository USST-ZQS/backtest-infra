from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.engine.walk_forward import split_walk_forward_periods


def test_walk_forward_split():
    periods = split_walk_forward_periods("2023-01-01", "2023-03-01", train_days=20, test_days=10, step_days=10)
    assert periods
    assert periods[0]["train_start"].date().isoformat() == "2023-01-01"
    assert periods[0]["test_start"] == periods[0]["train_end"]
