from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any


@dataclass
class RiskDecision:
    allowed: bool
    reason: str = "ok"


class RiskManager:
    """Pre-trade checks for research backtests.

    This module intentionally does not know anything about exchange APIs or live
    order placement. It only validates Backtrader target-percent orders.
    """

    def __init__(
        self,
        initial_cash: float = 100000.0,
        max_position_pct: float = 0.2,
        max_total_exposure: float = 1.0,
        max_leverage: float = 1.0,
        max_drawdown_stop: float = 0.2,
        daily_loss_stop: float = 0.03,
        max_consecutive_losses: int = 5,
        min_order_interval: int = 0,
        allow_short: bool = False,
        allow_pyramiding: bool = False,
        allow_reversal: bool = False,
        stop_loss_pct: float = 0.0,
        take_profit_pct: float = 0.0,
        trailing_stop_pct: float = 0.0,
        max_symbol_exposure: float | None = None,
        max_total_notional: float | None = None,
        max_funding_rate_abs: float | None = None,
        max_turnover_per_day: float | None = None,
        max_trades_per_day: int | None = None,
        cooldown_bars_after_loss: int = 0,
        min_available_margin_pct: float = 0.0,
        **_: Any,
    ):
        self.initial_cash = float(initial_cash)
        self.max_position_pct = float(max_position_pct)
        self.max_total_exposure = float(max_total_exposure)
        self.max_leverage = float(max_leverage)
        self.max_drawdown_stop = float(max_drawdown_stop)
        self.daily_loss_stop = float(daily_loss_stop)
        self.max_consecutive_losses = int(max_consecutive_losses)
        self.min_order_interval = int(min_order_interval)
        self.allow_short = bool(allow_short)
        self.allow_pyramiding = bool(allow_pyramiding)
        self.allow_reversal = bool(allow_reversal)
        self.stop_loss_pct = float(stop_loss_pct)
        self.take_profit_pct = float(take_profit_pct)
        self.trailing_stop_pct = float(trailing_stop_pct)
        self.max_symbol_exposure = float(max_symbol_exposure) if max_symbol_exposure is not None else self.max_position_pct
        self.max_total_notional = float(max_total_notional) if max_total_notional is not None else None
        self.max_funding_rate_abs = float(max_funding_rate_abs) if max_funding_rate_abs is not None else None
        self.max_turnover_per_day = float(max_turnover_per_day) if max_turnover_per_day is not None else None
        self.max_trades_per_day = int(max_trades_per_day) if max_trades_per_day is not None else None
        self.cooldown_bars_after_loss = int(cooldown_bars_after_loss)
        self.min_available_margin_pct = float(min_available_margin_pct)

        self.peak_equity = self.initial_cash
        self.day_start_equity: dict[date, float] = {}
        self.consecutive_losses = 0
        self.last_order_bar: dict[str, int] = {}
        self.loss_cooldown_until: dict[str, int] = {}
        self.daily_turnover: dict[date, float] = {}
        self.daily_trade_count: dict[date, int] = {}

    def update_equity(self, equity: float, current_date: date | None = None) -> None:
        self.peak_equity = max(self.peak_equity, float(equity))
        if current_date and current_date not in self.day_start_equity:
            self.day_start_equity[current_date] = float(equity)

    def record_trade_pnl(self, pnl: float) -> None:
        self.consecutive_losses = self.consecutive_losses + 1 if pnl < 0 else 0

    def check_target_percent(self, strategy, data, target_pct: float) -> RiskDecision:
        broker = strategy.broker
        value = float(broker.getvalue())
        if value <= 0:
            return RiskDecision(False, "broker value is non-positive")

        current_dt = strategy.datetime.datetime(0)
        self.update_equity(value, current_dt.date())
        drawdown = 1.0 - value / self.peak_equity if self.peak_equity else 0.0
        if drawdown >= self.max_drawdown_stop:
            return RiskDecision(False, f"max drawdown stop reached: {drawdown:.2%}")

        day_start = self.day_start_equity.get(current_dt.date(), value)
        if day_start > 0 and (day_start - value) / day_start >= self.daily_loss_stop:
            return RiskDecision(False, "daily loss stop reached")

        if self.consecutive_losses >= self.max_consecutive_losses:
            return RiskDecision(False, "max consecutive losses reached")

        if target_pct < 0 and not self.allow_short:
            return RiskDecision(False, "short selling disabled")

        data_name = getattr(data, "_name", "data")
        bar = len(data)
        if bar < self.loss_cooldown_until.get(data_name, -1):
            return RiskDecision(False, "loss cooldown active")
        last_bar = self.last_order_bar.get(data_name)
        if last_bar is not None and bar - last_bar < self.min_order_interval:
            return RiskDecision(False, "min order interval not reached")

        position = strategy.getposition(data)
        current_pct = 0.0
        if data.close[0] and value:
            current_pct = float(position.size * data.close[0] / value)

        if self.max_funding_rate_abs is not None:
            try:
                funding_rate = abs(float(data.funding_rate[0]))
            except Exception:
                funding_rate = 0.0
            if funding_rate > self.max_funding_rate_abs:
                return RiskDecision(False, "funding rate limit exceeded")

        if abs(target_pct) > min(self.max_position_pct, self.max_symbol_exposure):
            return RiskDecision(False, "single position exposure exceeded")
        if position.size != 0:
            same_direction = (current_pct > 0 and target_pct > current_pct) or (current_pct < 0 and target_pct < current_pct)
            reversal = current_pct * target_pct < 0
            if same_direction and not self.allow_pyramiding:
                return RiskDecision(False, "pyramiding disabled")
            if reversal and not self.allow_reversal:
                return RiskDecision(False, "reversal disabled")

        total_exposure = 0.0
        for feed in strategy.datas:
            pos = strategy.getposition(feed)
            price = float(feed.close[0]) if len(feed) else 0.0
            pct = float(pos.size * price / value) if value and price else 0.0
            if feed is data:
                pct = target_pct
            total_exposure += abs(pct)
        if self.max_total_notional is not None and total_exposure * value > self.max_total_notional:
            return RiskDecision(False, "total notional exceeded")
        if total_exposure > self.max_total_exposure:
            return RiskDecision(False, "total exposure exceeded")
        if total_exposure > self.max_leverage:
            return RiskDecision(False, "max leverage exceeded")
        day = current_dt.date()
        price = float(data.close[0]) if len(data) else 0.0
        target_notional = abs(target_pct) * value
        current_notional = abs(position.size * price)
        incremental_turnover = abs(target_notional - current_notional)
        if self.max_turnover_per_day is not None and self.daily_turnover.get(day, 0.0) + incremental_turnover > self.max_turnover_per_day:
            return RiskDecision(False, "daily turnover limit exceeded")
        if self.max_trades_per_day is not None and self.daily_trade_count.get(day, 0) >= self.max_trades_per_day:
            return RiskDecision(False, "daily trade count limit exceeded")
        return RiskDecision(True)

    def mark_order(self, data, bar: int, notional: float = 0.0, current_date: date | None = None) -> None:
        self.last_order_bar[getattr(data, "_name", "data")] = int(bar)
        if current_date is not None:
            self.daily_turnover[current_date] = self.daily_turnover.get(current_date, 0.0) + abs(float(notional))
            self.daily_trade_count[current_date] = self.daily_trade_count.get(current_date, 0) + 1

    def mark_loss_cooldown(self, data_name: str, current_bar: int) -> None:
        if self.cooldown_bars_after_loss > 0:
            self.loss_cooldown_until[data_name] = current_bar + self.cooldown_bars_after_loss
