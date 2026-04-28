from __future__ import annotations

from src.settings import ensure_backtrader_on_path

ensure_backtrader_on_path()

import backtrader as bt

from .base_strategy import BASE_STRATEGY_PARAMS, BaseStrategy
from .schema import COMMON_STAKE_PARAM, StrategyParam, StrategySchema


class SMACrossStrategy(BaseStrategy):
    PARAM_SCHEMA = StrategySchema(
        name="sma_cross",
        label="均线交叉",
        description="短均线上穿长均线开多，下穿平仓。",
        params=[
            StrategyParam("fast_period", "快线周期", "int", 20, 2, 500, 1),
            StrategyParam("slow_period", "慢线周期", "int", 60, 3, 800, 1),
            COMMON_STAKE_PARAM,
        ],
    )
    params = BASE_STRATEGY_PARAMS + (
        ("fast_period", 20),
        ("slow_period", 60),
    )

    def __init__(self):
        super().__init__()
        self.fast = {}
        self.slow = {}
        self.cross = {}
        for data in self.datas:
            self.fast[data] = bt.ind.SMA(data.close, period=self.p.fast_period)
            self.slow[data] = bt.ind.SMA(data.close, period=self.p.slow_period)
            self.cross[data] = bt.ind.CrossOver(self.fast[data], self.slow[data])

    def next(self):
        self.record_bar()
        for data in self.datas:
            if len(data) < self.p.slow_period:
                continue
            pos = self.getposition(data)
            if pos.size == 0 and self.cross[data][0] > 0:
                self.safe_target_percent(data, self.p.stake_pct)
            elif pos.size > 0 and self.cross[data][0] < 0:
                self.close_position(data)
            elif pos.size < 0 and self.cross[data][0] > 0:
                self.close_position(data)
