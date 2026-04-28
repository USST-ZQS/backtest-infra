from __future__ import annotations

from src.settings import ensure_backtrader_on_path

ensure_backtrader_on_path()

import backtrader as bt

from .base_strategy import BASE_STRATEGY_PARAMS, BaseStrategy
from .schema import COMMON_STAKE_PARAM, StrategyParam, StrategySchema


class BollingerMeanReversionStrategy(BaseStrategy):
    PARAM_SCHEMA = StrategySchema(
        name="bollinger_mean_reversion",
        label="布林带均值回归",
        description="价格跌破下轨开多，回到中轨或上轨附近平仓。",
        params=[
            StrategyParam("period", "布林周期", "int", 20, 5, 200, 1),
            StrategyParam("devfactor", "标准差倍数", "float", 2.0, 0.5, 5.0, 0.1),
            StrategyParam("exit_midline", "中轨退出", "bool", True),
            COMMON_STAKE_PARAM,
        ],
    )
    params = BASE_STRATEGY_PARAMS + (
        ("period", 20),
        ("devfactor", 2.0),
        ("exit_midline", True),
    )

    def __init__(self):
        super().__init__()
        self.bbands = {data: bt.ind.BollingerBands(data.close, period=self.p.period, devfactor=self.p.devfactor) for data in self.datas}

    def next(self):
        self.record_bar()
        for data in self.datas:
            if len(data) < self.p.period + 2:
                continue
            band = self.bbands[data]
            pos = self.getposition(data)
            if pos.size == 0 and data.close[0] < band.bot[0]:
                self.safe_target_percent(data, self.p.stake_pct)
            elif pos.size > 0:
                exit_line = band.mid[0] if self.p.exit_midline else band.top[0]
                if data.close[0] >= exit_line:
                    self.close_position(data)
