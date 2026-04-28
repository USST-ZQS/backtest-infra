from __future__ import annotations

from src.engine.commission import CryptoCommissionInfo, fee_for_exchange


def configure_broker(cerebro, config: dict, exchange: str, market: str, initial_cash: float | None = None, commission: float | None = None, slippage: float | None = None):
    backtest_cfg = config.get("backtest", {})
    cash = float(initial_cash if initial_cash is not None else backtest_cfg.get("initial_cash", 100000))
    slip = float(slippage if slippage is not None else backtest_cfg.get("slippage", 0.0002))
    taker_fee, maker_fee = fee_for_exchange(config, exchange, market)
    taker_fee = float(commission if commission is not None else taker_fee)

    cerebro.broker.setcash(cash)
    cerebro.broker.addcommissioninfo(CryptoCommissionInfo(taker_fee=taker_fee, maker_fee=maker_fee))
    cerebro.broker.set_slippage_perc(perc=slip, slip_open=True, slip_limit=True, slip_match=True, slip_out=False)
    return {"initial_cash": cash, "taker_fee": taker_fee, "maker_fee": maker_fee, "slippage": slip}
