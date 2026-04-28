from __future__ import annotations

import numpy as np
import pandas as pd

from src.analyzers.drawdown import calculate_drawdown_curve, max_drawdown_duration
from src.utils.metrics import safe_div


def calculate_performance_metrics(equity_curve: pd.DataFrame, risk_free_rate: float = 0.0) -> dict[str, float]:
    if equity_curve.empty or "equity" not in equity_curve:
        return _empty_metrics()

    df = equity_curve.copy()
    df["datetime"] = pd.to_datetime(df["datetime"], utc=True)
    df = df.sort_values("datetime").drop_duplicates("datetime")
    df = df.set_index("datetime")
    equity = df["equity"].astype(float).dropna()
    if len(equity) < 2:
        return _empty_metrics()

    returns = equity.pct_change().replace([np.inf, -np.inf], np.nan).dropna()
    daily_equity = equity.resample("1D").last().dropna()
    daily_returns = daily_equity.pct_change().dropna()
    periods_per_year = 365.0
    days = max((equity.index[-1] - equity.index[0]).total_seconds() / 86400.0, 1.0)
    total_return = equity.iloc[-1] / equity.iloc[0] - 1.0
    cagr = (equity.iloc[-1] / equity.iloc[0]) ** (365.0 / days) - 1.0 if equity.iloc[0] > 0 else 0.0
    ann_return = daily_returns.mean() * periods_per_year if len(daily_returns) else cagr
    volatility = daily_returns.std(ddof=0) * np.sqrt(periods_per_year) if len(daily_returns) else 0.0
    downside = daily_returns[daily_returns < 0]
    downside_vol = downside.std(ddof=0) * np.sqrt(periods_per_year) if len(downside) else 0.0
    excess = daily_returns - risk_free_rate / periods_per_year if len(daily_returns) else pd.Series(dtype=float)
    sharpe = safe_div(excess.mean() * periods_per_year, excess.std(ddof=0) * np.sqrt(periods_per_year)) if len(excess) else 0.0
    sortino = safe_div(excess.mean() * periods_per_year, downside_vol)

    drawdown_curve = calculate_drawdown_curve(equity_curve)
    max_dd = float(drawdown_curve["drawdown"].min()) if not drawdown_curve.empty else 0.0
    calmar = safe_div(cagr, abs(max_dd))
    var_95 = float(np.quantile(daily_returns, 0.05)) if len(daily_returns) else 0.0
    cvar_95 = float(daily_returns[daily_returns <= var_95].mean()) if len(daily_returns[daily_returns <= var_95]) else 0.0

    return {
        "total_return": float(total_return),
        "annual_return": float(ann_return),
        "CAGR": float(cagr),
        "daily_return_mean": float(daily_returns.mean()) if len(daily_returns) else 0.0,
        "daily_return_std": float(daily_returns.std(ddof=0)) if len(daily_returns) else 0.0,
        "max_drawdown": max_dd,
        "max_drawdown_duration": float(max_drawdown_duration(drawdown_curve)),
        "volatility": float(volatility),
        "downside_volatility": float(downside_vol),
        "VaR_95": var_95,
        "CVaR_95": cvar_95,
        "Sharpe Ratio": float(sharpe),
        "Sortino Ratio": float(sortino),
        "Calmar Ratio": float(calmar),
    }


def _empty_metrics() -> dict[str, float]:
    keys = [
        "total_return",
        "annual_return",
        "CAGR",
        "daily_return_mean",
        "daily_return_std",
        "max_drawdown",
        "max_drawdown_duration",
        "volatility",
        "downside_volatility",
        "VaR_95",
        "CVaR_95",
        "Sharpe Ratio",
        "Sortino Ratio",
        "Calmar Ratio",
    ]
    return {key: 0.0 for key in keys}
