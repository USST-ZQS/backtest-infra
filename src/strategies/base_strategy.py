from __future__ import annotations

import math
from typing import Any

from src.settings import ensure_backtrader_on_path

ensure_backtrader_on_path()

import backtrader as bt

from src.engine.risk_manager import RiskManager
from src.engine.perpetual import calculate_funding_payment, estimate_liquidation_price
from src.engine.slippage import FixedSlippageModel


BASE_STRATEGY_PARAMS = (
    ("stake_pct", 0.2),
    ("risk_manager", None),
    ("slippage_model", None),
    ("funding_interval_hours", 8),
    ("leverage", 1.0),
    ("margin_mode", "cross"),
    ("maintenance_margin_rate", 0.005),
    ("liquidation_enabled", False),
    ("printlog", False),
    ("strategy_id", None),
)


class BaseStrategy(bt.Strategy):
    params = BASE_STRATEGY_PARAMS

    def __init__(self):
        self.orders = []
        self.trade_records = []
        self.order_records = []
        self.funding_records = []
        self.liquidation_records = []
        self.equity_curve = []
        self.risk_rejections = []
        self.position_state = {}
        self.risk_exit_reason = {}
        self._funding_settled_keys = set()
        self.risk_manager = self.p.risk_manager or RiskManager()
        self.slippage_model = self.p.slippage_model or FixedSlippageModel()

    def log(self, txt: str) -> None:
        if self.p.printlog:
            dt = self.datetime.datetime(0).isoformat()
            print(f"{dt} {txt}")

    def record_bar(self) -> None:
        dt = self.datetime.datetime(0)
        value = float(self.broker.getvalue())
        cash = float(self.broker.getcash())
        total_notional = 0.0
        row = {"datetime": dt, "equity": value, "cash": cash}
        for data in self.datas:
            name = getattr(data, "_name", "data")
            pos = self.getposition(data)
            price = float(data.close[0]) if len(data) else math.nan
            notional = abs(float(pos.size) * price) if price == price else 0.0
            total_notional += notional
            row[f"{name}_position"] = float(pos.size)
            row[f"{name}_notional"] = notional
            row[f"{name}_close"] = price
        self.equity_curve.append(row)
        if self.risk_manager:
            self.risk_manager.update_equity(value, dt.date())
        self._apply_funding(dt)
        self._check_position_risk()

    def safe_target_percent(self, data, target_pct: float):
        target_pct = float(target_pct)
        if abs(target_pct) < 1e-12:
            order = self.order_target_percent(data=data, target=0.0)
            if order:
                self.orders.append(order)
            return order

        decision = self.risk_manager.check_target_percent(self, data, target_pct) if self.risk_manager else None
        if decision and not decision.allowed:
            self.risk_rejections.append(
                {
                    "datetime": self.datetime.datetime(0),
                    "symbol": getattr(data, "_name", "data"),
                    "target_pct": target_pct,
                    "reason": decision.reason,
                }
            )
            return None

        order = self.order_target_percent(data=data, target=target_pct)
        if order:
            self.orders.append(order)
            if self.risk_manager:
                self.risk_manager.mark_order(data, len(data))
        return order

    def close_position(self, data):
        return self.safe_target_percent(data, 0.0)

    def _apply_funding(self, dt) -> None:
        interval = int(self.p.funding_interval_hours or 0)
        if interval <= 0:
            return
        if dt.minute != 0 or dt.hour % interval != 0:
            return
        for data in self.datas:
            pos = self.getposition(data)
            if pos.size == 0:
                continue
            funding_rate = self.line_value(data, "funding_rate", default=0.0)
            if funding_rate == 0.0:
                continue
            key = (getattr(data, "_name", "data"), dt)
            if key in self._funding_settled_keys:
                continue
            price = self.line_value(data, "mark_price", default=float(data.close[0]))
            notional = abs(float(pos.size) * price)
            side = "long" if pos.size > 0 else "short"
            payment = calculate_funding_payment(notional, funding_rate, side)
            if hasattr(self.broker, "add_cash"):
                self.broker.add_cash(payment)
            self.funding_records.append(
                {
                    "datetime": dt,
                    "symbol": getattr(data, "_name", "data"),
                    "side": side,
                    "position_size": float(pos.size),
                    "price": price,
                    "notional": notional,
                    "funding_rate": funding_rate,
                    "funding_payment": payment,
                }
            )
            self._funding_settled_keys.add(key)

    def _check_position_risk(self) -> None:
        for data in self.datas:
            pos = self.getposition(data)
            name = getattr(data, "_name", "data")
            if pos.size == 0:
                self.position_state.pop(name, None)
                continue
            price = float(data.close[0])
            state = self.position_state.setdefault(
                name,
                {
                    "entry_price": float(pos.price) if pos.price else price,
                    "entry_time": self.datetime.datetime(0),
                    "max_price": price,
                    "min_price": price,
                    "mfe": 0.0,
                    "mae": 0.0,
                },
            )
            state["max_price"] = max(float(state["max_price"]), price)
            state["min_price"] = min(float(state["min_price"]), price)
            direction = 1.0 if pos.size > 0 else -1.0
            pnl_pct = direction * (price / float(state["entry_price"]) - 1.0)
            state["mfe"] = max(float(state.get("mfe", 0.0)), pnl_pct)
            state["mae"] = min(float(state.get("mae", 0.0)), pnl_pct)
            reason = None
            if getattr(self.risk_manager, "stop_loss_pct", 0.0) and pnl_pct <= -float(self.risk_manager.stop_loss_pct):
                reason = "止损"
            elif getattr(self.risk_manager, "take_profit_pct", 0.0) and pnl_pct >= float(self.risk_manager.take_profit_pct):
                reason = "止盈"
            elif getattr(self.risk_manager, "trailing_stop_pct", 0.0):
                trailing = float(self.risk_manager.trailing_stop_pct)
                if pos.size > 0 and price <= float(state["max_price"]) * (1.0 - trailing):
                    reason = "移动止损"
                elif pos.size < 0 and price >= float(state["min_price"]) * (1.0 + trailing):
                    reason = "移动止损"
            if self.p.liquidation_enabled:
                side = "long" if pos.size > 0 else "short"
                liq_price = estimate_liquidation_price(float(state["entry_price"]), self.p.leverage, side, self.p.maintenance_margin_rate)
                hit = price <= liq_price if side == "long" else price >= liq_price
                if hit:
                    reason = "强平"
                    self.liquidation_records.append(
                        {
                            "datetime": self.datetime.datetime(0),
                            "symbol": name,
                            "side": side,
                            "price": price,
                            "liquidation_price": liq_price,
                            "position_size": float(pos.size),
                        }
                    )
            if reason:
                self.risk_exit_reason[name] = reason
                self.close_position(data)

    def notify_order(self, order):
        if order.status in [order.Submitted, order.Accepted]:
            return
        data_name = getattr(order.data, "_name", "data")
        executed_price = float(order.executed.price or 0.0)
        theoretical_price = float(order.data.close[0]) if len(order.data) else executed_price
        notional = abs(float(order.executed.size) * executed_price)
        try:
            estimate = self.slippage_model.estimate(notional=notional, price=theoretical_price, data=order.data)
            model_cost = float(estimate.slippage_cost)
            model_pct = float(estimate.slippage_pct)
        except Exception:
            model_cost = 0.0
            model_pct = 0.0
        actual_cost = abs(executed_price - theoretical_price) * abs(float(order.executed.size))
        slippage_cost = max(actual_cost, model_cost)
        slippage_pct = slippage_cost / notional if notional else model_pct
        record: dict[str, Any] = {
            "datetime": self.datetime.datetime(0),
            "symbol": data_name,
            "status": order.getstatusname(),
            "side": "buy" if order.isbuy() else "sell",
            "size": float(order.executed.size),
            "price": executed_price,
            "theoretical_price": theoretical_price,
            "executed_price": executed_price,
            "value": float(order.executed.value),
            "notional": notional,
            "commission": float(order.executed.comm),
            "fee": float(order.executed.comm),
            "slippage_pct": slippage_pct,
            "slippage_cost": slippage_cost,
            "liquidity_type": "taker",
            "order_type": "market",
            "ref": order.ref,
        }
        self.order_records.append(record)
        self.log(f"ORDER {record}")

    def notify_trade(self, trade):
        if not trade.isclosed:
            return
        record = {
            "datetime": self.datetime.datetime(0),
            "symbol": getattr(trade.data, "_name", "data"),
            "pnl": float(trade.pnl),
            "pnlcomm": float(trade.pnlcomm),
            "barlen": int(trade.barlen),
            "holding_bars": int(trade.barlen),
            "size": float(trade.size),
            "price": float(trade.price),
            "commission": float(trade.commission),
            "entry_time": None,
            "exit_time": self.datetime.datetime(0),
            "exit_reason": self.risk_exit_reason.pop(getattr(trade.data, "_name", "data"), "策略信号"),
            "risk_exit_reason": None,
            "mfe": 0.0,
            "mae": 0.0,
        }
        state = self.position_state.get(getattr(trade.data, "_name", "data"), {})
        record["entry_time"] = state.get("entry_time")
        record["mfe"] = float(state.get("mfe", 0.0) or 0.0)
        record["mae"] = float(state.get("mae", 0.0) or 0.0)
        if record["exit_reason"] != "策略信号":
            record["risk_exit_reason"] = record["exit_reason"]
        self.trade_records.append(record)
        if self.risk_manager:
            self.risk_manager.record_trade_pnl(float(trade.pnlcomm))
            if float(trade.pnlcomm) < 0:
                self.risk_manager.mark_loss_cooldown(getattr(trade.data, "_name", "data"), len(trade.data))
        self.log(f"TRADE {record}")

    @staticmethod
    def line_value(data, name: str, default: float = 0.0) -> float:
        try:
            value = float(getattr(data, name)[0])
            return default if math.isnan(value) else value
        except Exception:
            return default
