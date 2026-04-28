from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


def estimate_fixed_slippage(notional: float, slippage_pct: float = 0.0002) -> float:
    return abs(float(notional)) * float(slippage_pct)


def volatility_adjusted_slippage(base_slippage: float, volatility: float | None, multiplier: float = 1.0) -> float:
    if volatility is None or pd.isna(volatility):
        return float(base_slippage)
    return float(base_slippage) * (1.0 + max(float(volatility), 0.0) * multiplier)


def volume_impact_slippage(notional: float, bar_quote_volume: float | None, impact_factor: float = 0.1) -> float:
    if not bar_quote_volume or pd.isna(bar_quote_volume) or bar_quote_volume <= 0:
        return 0.0
    participation = min(abs(notional) / float(bar_quote_volume), 1.0)
    return abs(notional) * impact_factor * np.sqrt(participation) * 0.0001


@dataclass
class SlippageEstimate:
    slippage_pct: float
    slippage_cost: float


class FixedSlippageModel:
    def __init__(self, slippage_pct: float = 0.0002):
        self.slippage_pct = float(slippage_pct)

    def estimate(self, notional: float, price: float | None = None, data=None) -> SlippageEstimate:
        return SlippageEstimate(self.slippage_pct, abs(float(notional)) * self.slippage_pct)


class SpreadSlippageModel:
    def __init__(self, half_spread_pct: float = 0.0001):
        self.half_spread_pct = float(half_spread_pct)

    def estimate(self, notional: float, price: float | None = None, data=None) -> SlippageEstimate:
        return SlippageEstimate(self.half_spread_pct, abs(float(notional)) * self.half_spread_pct)


class VolumeParticipationSlippageModel:
    def __init__(self, impact_factor: float = 0.1):
        self.impact_factor = float(impact_factor)

    def estimate(self, notional: float, price: float | None = None, data=None) -> SlippageEstimate:
        quote_volume = None
        if data is not None:
            try:
                quote_volume = float(data.quote_volume[0])
            except Exception:
                quote_volume = None
        cost = volume_impact_slippage(notional, quote_volume, self.impact_factor)
        pct = cost / abs(float(notional)) if notional else 0.0
        return SlippageEstimate(float(pct), float(cost))


class VolatilityAdjustedSlippageModel:
    def __init__(self, base_slippage: float = 0.0002, multiplier: float = 1.0):
        self.base_slippage = float(base_slippage)
        self.multiplier = float(multiplier)

    def estimate(self, notional: float, price: float | None = None, data=None) -> SlippageEstimate:
        volatility = None
        if data is not None:
            try:
                volatility = float(data.volatility_20[0])
            except Exception:
                volatility = None
        pct = volatility_adjusted_slippage(self.base_slippage, volatility, self.multiplier)
        return SlippageEstimate(float(pct), abs(float(notional)) * float(pct))


class CompositeSlippageModel:
    def __init__(self, models: list | None = None):
        self.models = models or [FixedSlippageModel()]

    def estimate(self, notional: float, price: float | None = None, data=None) -> SlippageEstimate:
        estimates = [m.estimate(notional, price=price, data=data) for m in self.models]
        return SlippageEstimate(
            slippage_pct=sum(e.slippage_pct for e in estimates),
            slippage_cost=sum(e.slippage_cost for e in estimates),
        )


def build_slippage_model(mode: str = "fixed_pct", slippage_pct: float = 0.0002):
    if mode == "volatility":
        return VolatilityAdjustedSlippageModel(base_slippage=slippage_pct)
    if mode == "volume_impact":
        return CompositeSlippageModel([FixedSlippageModel(slippage_pct), VolumeParticipationSlippageModel()])
    if mode == "composite":
        return CompositeSlippageModel([FixedSlippageModel(slippage_pct), VolatilityAdjustedSlippageModel(slippage_pct), VolumeParticipationSlippageModel()])
    return FixedSlippageModel(slippage_pct)
