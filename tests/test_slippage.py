from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.engine.slippage import FixedSlippageModel, VolumeParticipationSlippageModel


def test_slippage_models_return_cost():
    fixed = FixedSlippageModel(0.001).estimate(10000)
    assert fixed.slippage_cost == 10
    impact = VolumeParticipationSlippageModel().estimate(10000)
    assert impact.slippage_cost == 0
