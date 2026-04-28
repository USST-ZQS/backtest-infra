from __future__ import annotations

from src.settings import ensure_backtrader_on_path

ensure_backtrader_on_path()

import backtrader as bt

from .base_strategy import BASE_STRATEGY_PARAMS, BaseStrategy
from .schema import COMMON_STAKE_PARAM, StrategyParam, StrategySchema


class FundingFilterStrategy(BaseStrategy):
    """SMA signal gated by funding rate.

    This is the first runnable version of a wrapper-style strategy. The
    `base_strategy` parameter is reserved for later composition with other
    strategy classes.
    """

    PARAM_SCHEMA = StrategySchema(
        name="funding_filter",
        label="资金费率过滤",
        description="均线趋势信号叠加资金费率过滤，资金费率过高时不新开多仓。",
        params=[
            StrategyParam("funding_threshold", "资金费率阈值", "float", 0.0001, -0.01, 0.01, 0.0001),
            StrategyParam("fast_period", "快线周期", "int", 20, 2, 500, 1),
            StrategyParam("slow_period", "慢线周期", "int", 60, 3, 800, 1),
            COMMON_STAKE_PARAM,
        ],
    )
    params = BASE_STRATEGY_PARAMS + (
        ("funding_threshold", 0.0001),
        ("fast_period", 20),
        ("slow_period", 60),
        ("base_strategy", "sma_cross"),
    )

    def __init__(self):
        super().__init__()
        self.fast = {data: bt.ind.SMA(data.close, period=self.p.fast_period) for data in self.datas}
        self.slow = {data: bt.ind.SMA(data.close, period=self.p.slow_period) for data in self.datas}
        self.cross = {data: bt.ind.CrossOver(self.fast[data], self.slow[data]) for data in self.datas}

    def next(self):
        self.record_bar()
        for data in self.datas:
            if len(data) < self.p.slow_period:
                continue
            funding = self.line_value(data, "funding_rate", default=0.0)
            pos = self.getposition(data)
            if funding > self.p.funding_threshold and pos.size > 0:
                self.close_position(data)
                continue
            if pos.size == 0 and self.cross[data][0] > 0 and funding <= self.p.funding_threshold:
                self.safe_target_percent(data, self.p.stake_pct)
            elif pos.size > 0 and self.cross[data][0] < 0:
                self.close_position(data)
