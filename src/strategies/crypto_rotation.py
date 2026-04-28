from __future__ import annotations

from .base_strategy import BASE_STRATEGY_PARAMS, BaseStrategy
from .schema import StrategyParam, StrategySchema


class CryptoRotationStrategy(BaseStrategy):
    PARAM_SCHEMA = StrategySchema(
        name="crypto_rotation",
        label="多币种动量轮动",
        description="按动量选择 Top N 币种，支持资金费率过滤和 BTC 趋势过滤。",
        params=[
            StrategyParam("lookback_momentum", "动量窗口", "int", 24, 3, 500, 1),
            StrategyParam("top_n", "持有数量", "int", 2, 1, 20, 1),
            StrategyParam("rebalance_interval", "调仓间隔", "int", 24, 1, 500, 1),
            StrategyParam("max_position_pct", "单币最大仓位", "float", 0.2, 0.01, 1.0, 0.01),
            StrategyParam("use_btc_filter", "启用 BTC 过滤", "bool", False),
            StrategyParam("btc_symbol", "BTC 标的名", "select", "BTCUSDT", options=["BTCUSDT"]),
            StrategyParam("volatility_filter", "波动过滤上限", "float", 1.0, 0.0, 5.0, 0.1),
            StrategyParam("funding_filter_enabled", "启用资金费率过滤", "bool", True),
            StrategyParam("funding_threshold", "资金费率上限", "float", 0.0003, -0.01, 0.01, 0.0001),
        ],
    )
    params = BASE_STRATEGY_PARAMS + (
        ("lookback_momentum", 24),
        ("top_n", 2),
        ("rebalance_interval", 24),
        ("max_position_pct", 0.2),
        ("use_btc_filter", False),
        ("btc_symbol", "BTCUSDT"),
        ("volatility_filter", 1.0),
        ("funding_filter_enabled", True),
        ("funding_threshold", 0.0003),
    )

    def next(self):
        self.record_bar()
        if len(self.data0) < self.p.lookback_momentum + 2:
            return
        if len(self.data0) % self.p.rebalance_interval != 0:
            return
        if self.p.use_btc_filter and not self._btc_filter_ok():
            for data in self.datas:
                self.close_position(data)
            return
        ranked = []
        for data in self.datas:
            if len(data) < self.p.lookback_momentum + 1:
                continue
            if self.p.funding_filter_enabled and self.line_value(data, "funding_rate", 0.0) > self.p.funding_threshold:
                continue
            vol = self.line_value(data, "volatility_20", 0.0)
            if vol > self.p.volatility_filter:
                continue
            prev = float(data.close[-self.p.lookback_momentum])
            if prev <= 0:
                continue
            momentum = float(data.close[0] / prev - 1.0)
            ranked.append((momentum, data, vol))
        selected = [data for _, data, _ in sorted(ranked, key=lambda x: x[0], reverse=True)[: self.p.top_n]]
        target = min(float(self.p.max_position_pct), 1.0 / max(len(selected), 1))
        for data in self.datas:
            self.safe_target_percent(data, target if data in selected else 0.0)

    def _btc_filter_ok(self) -> bool:
        for data in self.datas:
            if getattr(data, "_name", "") == self.p.btc_symbol and len(data) > self.p.lookback_momentum:
                return float(data.close[0]) >= float(data.close[-self.p.lookback_momentum])
        return True
