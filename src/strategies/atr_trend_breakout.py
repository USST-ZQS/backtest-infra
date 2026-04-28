from __future__ import annotations

from src.settings import ensure_backtrader_on_path

ensure_backtrader_on_path()

import backtrader as bt

from .base_strategy import BASE_STRATEGY_PARAMS, BaseStrategy
from .schema import COMMON_STAKE_PARAM, StrategyParam, StrategySchema


class ATRTrendBreakoutStrategy(BaseStrategy):
    PARAM_SCHEMA = StrategySchema(
        name="atr_trend_breakout",
        label="ATR 趋势突破",
        description="突破通道并满足 ATR 波动过滤后开多，跌破 ATR 跟踪止损平仓。",
        params=[
            StrategyParam("lookback", "突破窗口", "int", 50, 10, 500, 1),
            StrategyParam("atr_period", "ATR 周期", "int", 14, 2, 100, 1),
            StrategyParam("atr_mult", "ATR 止损倍数", "float", 3.0, 0.5, 10.0, 0.1),
            COMMON_STAKE_PARAM,
        ],
    )
    params = BASE_STRATEGY_PARAMS + (
        ("lookback", 50),
        ("atr_period", 14),
        ("atr_mult", 3.0),
    )

    def __init__(self):
        super().__init__()
        self.highest = {data: bt.ind.Highest(data.high(-1), period=self.p.lookback) for data in self.datas}
        self.atr = {data: bt.ind.ATR(data, period=self.p.atr_period) for data in self.datas}
        self.trailing_stop = {}

    def next(self):
        self.record_bar()
        for data in self.datas:
            if len(data) < max(self.p.lookback, self.p.atr_period) + 2:
                continue
            pos = self.getposition(data)
            if pos.size == 0 and data.close[0] > self.highest[data][0]:
                self.trailing_stop[data] = float(data.close[0] - self.atr[data][0] * self.p.atr_mult)
                self.safe_target_percent(data, self.p.stake_pct)
            elif pos.size > 0:
                stop = max(self.trailing_stop.get(data, 0.0), float(data.close[0] - self.atr[data][0] * self.p.atr_mult))
                self.trailing_stop[data] = stop
                if data.close[0] < stop:
                    self.close_position(data)
