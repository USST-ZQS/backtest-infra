from __future__ import annotations

from src.settings import ensure_backtrader_on_path

ensure_backtrader_on_path()

import backtrader as bt

from .base_strategy import BASE_STRATEGY_PARAMS, BaseStrategy
from .schema import COMMON_STAKE_PARAM, StrategyParam, StrategySchema


class RSIMeanReversionStrategy(BaseStrategy):
    PARAM_SCHEMA = StrategySchema(
        name="rsi_mean_reversion",
        label="RSI 均值回归",
        description="RSI 低于超卖阈值开多，高于超买阈值平仓。",
        params=[
            StrategyParam("rsi_period", "RSI 周期", "int", 14, 2, 100, 1),
            StrategyParam("oversold", "超卖阈值", "float", 30.0, 1.0, 50.0, 1.0),
            StrategyParam("overbought", "超买阈值", "float", 70.0, 50.0, 99.0, 1.0),
            COMMON_STAKE_PARAM,
        ],
    )
    params = BASE_STRATEGY_PARAMS + (
        ("rsi_period", 14),
        ("oversold", 30),
        ("overbought", 70),
    )

    def __init__(self):
        super().__init__()
        self.rsi = {data: bt.ind.RSI(data.close, period=self.p.rsi_period) for data in self.datas}

    def next(self):
        self.record_bar()
        for data in self.datas:
            if len(data) < self.p.rsi_period + 2:
                continue
            pos = self.getposition(data)
            rsi = self.rsi[data][0]
            if pos.size == 0 and rsi < self.p.oversold:
                self.safe_target_percent(data, self.p.stake_pct)
            elif pos.size > 0 and rsi > self.p.overbought:
                self.close_position(data)
