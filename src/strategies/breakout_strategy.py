from __future__ import annotations

from src.settings import ensure_backtrader_on_path

ensure_backtrader_on_path()

import backtrader as bt

from .base_strategy import BASE_STRATEGY_PARAMS, BaseStrategy
from .schema import COMMON_STAKE_PARAM, StrategyParam, StrategySchema


class BreakoutStrategy(BaseStrategy):
    PARAM_SCHEMA = StrategySchema(
        name="breakout",
        label="突破策略",
        description="突破过去 N 根最高价开多，跌破退出窗口低点平仓。",
        params=[
            StrategyParam("lookback", "突破窗口", "int", 48, 5, 500, 1),
            StrategyParam("exit_lookback", "退出窗口", "int", 24, 2, 300, 1),
            StrategyParam("atr_stop", "ATR 止损倍数", "float", 0.0, 0.0, 10.0, 0.5),
            COMMON_STAKE_PARAM,
        ],
    )
    params = BASE_STRATEGY_PARAMS + (
        ("lookback", 48),
        ("exit_lookback", 24),
        ("atr_stop", 0.0),
    )

    def __init__(self):
        super().__init__()
        self.highest = {data: bt.ind.Highest(data.high(-1), period=self.p.lookback) for data in self.datas}
        self.lowest = {data: bt.ind.Lowest(data.low(-1), period=self.p.exit_lookback) for data in self.datas}

    def next(self):
        self.record_bar()
        for data in self.datas:
            if len(data) < max(self.p.lookback, self.p.exit_lookback) + 2:
                continue
            pos = self.getposition(data)
            if pos.size == 0 and data.close[0] > self.highest[data][0]:
                self.safe_target_percent(data, self.p.stake_pct)
            elif pos.size > 0 and data.close[0] < self.lowest[data][0]:
                self.close_position(data)
