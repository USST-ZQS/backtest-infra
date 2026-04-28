from __future__ import annotations

from .base_strategy import BASE_STRATEGY_PARAMS, BaseStrategy
from .schema import COMMON_STAKE_PARAM, StrategyParam, StrategySchema


class MultiFactorStrategy(BaseStrategy):
    PARAM_SCHEMA = StrategySchema(
        name="multi_factor",
        label="多因子打分",
        description="使用动量、波动、成交量、资金费率、OI 和基差构建综合分数。",
        params=[
            StrategyParam("buy_threshold", "买入阈值", "float", 1.0, -5.0, 5.0, 0.1),
            StrategyParam("sell_threshold", "卖出阈值", "float", -1.0, -5.0, 5.0, 0.1),
            StrategyParam("return_weight", "动量权重", "float", 1.0, -5.0, 5.0, 0.1),
            StrategyParam("volume_weight", "成交量权重", "float", 0.2, -5.0, 5.0, 0.1),
            StrategyParam("funding_weight", "资金费率权重", "float", -1.0, -5.0, 5.0, 0.1),
            StrategyParam("open_interest_weight", "OI 权重", "float", 0.3, -5.0, 5.0, 0.1),
            StrategyParam("rebalance_interval", "调仓间隔", "int", 1, 1, 240, 1),
            StrategyParam("top_n", "Top N", "int", 1, 1, 20, 1),
            COMMON_STAKE_PARAM,
        ],
    )
    params = BASE_STRATEGY_PARAMS + (
        ("buy_threshold", 1.0),
        ("sell_threshold", -1.0),
        ("return_weight", 1.0),
        ("volatility_weight", -0.5),
        ("volume_weight", 0.2),
        ("funding_weight", -1.0),
        ("open_interest_weight", 0.3),
        ("basis_weight", -0.3),
        ("rebalance_interval", 1),
        ("top_n", 1),
    )

    def _score(self, data) -> float:
        ret20 = self.line_value(data, "return_20", 0.0)
        vol20 = self.line_value(data, "volatility_20", 0.0)
        volume_ma = self.line_value(data, "volume_ma_20", 0.0)
        volume = float(data.volume[0]) if data.volume[0] else 0.0
        volume_ratio = volume / volume_ma - 1.0 if volume_ma > 0 else 0.0
        funding = self.line_value(data, "funding_rate", 0.0)
        basis = self.line_value(data, "basis_rate", 0.0)
        oi = self.line_value(data, "open_interest", 0.0)
        try:
            oi_prev = float(data.open_interest[-1])
        except Exception:
            oi_prev = oi
        oi_change = oi / oi_prev - 1.0 if oi_prev else 0.0
        return (
            self.p.return_weight * ret20
            + self.p.volatility_weight * vol20
            + self.p.volume_weight * volume_ratio
            + self.p.funding_weight * funding * 100.0
            + self.p.open_interest_weight * oi_change
            + self.p.basis_weight * basis * 100.0
        )

    def next(self):
        self.record_bar()
        for data in self.datas:
            if len(data) < 25:
                continue
            score = self._score(data)
            pos = self.getposition(data)
            if pos.size == 0 and score > self.p.buy_threshold:
                self.safe_target_percent(data, self.p.stake_pct)
            elif pos.size > 0 and score < self.p.sell_threshold:
                self.close_position(data)
