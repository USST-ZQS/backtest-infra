from __future__ import annotations

import pandas as pd

from src.utils.metrics import consecutive_counts, safe_div


def calculate_trade_metrics(
    trades: pd.DataFrame | list[dict],
    orders: pd.DataFrame | list[dict] | None = None,
    equity_curve: pd.DataFrame | list[dict] | None = None,
) -> dict[str, float]:
    df = pd.DataFrame(trades)
    order_df = pd.DataFrame(orders) if orders is not None else pd.DataFrame()
    if df.empty or "pnlcomm" not in df:
        order_metrics = _order_metrics(order_df)
        return {
            "total_trades": 0.0,
            "win_rate": 0.0,
            "profit_factor": 0.0,
            "average_win": 0.0,
            "average_loss": 0.0,
            "payoff_ratio": 0.0,
            "expectancy": 0.0,
            "average_holding_period": 0.0,
            "max_consecutive_wins": 0.0,
            "max_consecutive_losses": 0.0,
            "total_commission": order_metrics["total_commission"],
            "estimated_slippage_cost": order_metrics["estimated_slippage_cost"],
            "turnover": order_metrics["turnover"],
            "exposure_time": _exposure_time(equity_curve),
        }
    pnl = df["pnlcomm"].astype(float)
    wins = pnl[pnl > 0]
    losses = pnl[pnl < 0]
    win_flags = [v > 0 for v in pnl.tolist()]
    max_wins, max_losses = consecutive_counts(win_flags)
    gross_profit = float(wins.sum())
    gross_loss = abs(float(losses.sum()))
    average_win = float(wins.mean()) if len(wins) else 0.0
    average_loss = float(losses.mean()) if len(losses) else 0.0
    order_metrics = _order_metrics(order_df)
    trade_commission = float(df.get("commission", pd.Series(dtype=float)).astype(float).sum()) if "commission" in df else 0.0
    total_commission = order_metrics["total_commission"] or trade_commission
    turnover = order_metrics["turnover"]
    if turnover == 0.0 and {"price", "size"}.issubset(df.columns):
        turnover = float(df["price"].astype(float).mul(df["size"].astype(float).abs()).sum())
    return {
        "total_trades": float(len(df)),
        "win_rate": safe_div(len(wins), len(df)),
        "profit_factor": safe_div(gross_profit, gross_loss),
        "average_win": average_win,
        "average_loss": average_loss,
        "payoff_ratio": safe_div(average_win, abs(average_loss)),
        "expectancy": float(pnl.mean()) if len(pnl) else 0.0,
        "average_holding_period": float(df["barlen"].mean()) if "barlen" in df else 0.0,
        "max_consecutive_wins": float(max_wins),
        "max_consecutive_losses": float(max_losses),
        "total_commission": total_commission,
        "estimated_slippage_cost": order_metrics["estimated_slippage_cost"],
        "turnover": turnover,
        "exposure_time": _exposure_time(equity_curve),
    }


def _order_metrics(orders: pd.DataFrame) -> dict[str, float]:
    if orders.empty:
        return {"total_commission": 0.0, "estimated_slippage_cost": 0.0, "turnover": 0.0}
    total_commission = float(pd.to_numeric(orders.get("commission", 0.0), errors="coerce").fillna(0.0).sum()) if "commission" in orders else 0.0
    slippage = float(pd.to_numeric(orders.get("slippage_cost", 0.0), errors="coerce").fillna(0.0).sum()) if "slippage_cost" in orders else 0.0
    if "notional" in orders:
        turnover = float(pd.to_numeric(orders["notional"], errors="coerce").fillna(0.0).sum())
    elif {"price", "size"}.issubset(orders.columns):
        turnover = float(pd.to_numeric(orders["price"], errors="coerce").fillna(0.0).mul(pd.to_numeric(orders["size"], errors="coerce").fillna(0.0).abs()).sum())
    else:
        turnover = 0.0
    return {"total_commission": total_commission, "estimated_slippage_cost": slippage, "turnover": turnover}


def _exposure_time(equity_curve: pd.DataFrame | list[dict] | None) -> float:
    if equity_curve is None:
        return 0.0
    df = pd.DataFrame(equity_curve)
    if df.empty:
        return 0.0
    pos_cols = [c for c in df.columns if c.endswith("_position")]
    if not pos_cols:
        return 0.0
    exposed = df[pos_cols].abs().sum(axis=1) > 0
    return safe_div(float(exposed.sum()), float(len(df)))
