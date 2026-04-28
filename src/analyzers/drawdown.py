from __future__ import annotations

import pandas as pd


def calculate_drawdown_curve(equity_curve: pd.DataFrame) -> pd.DataFrame:
    if equity_curve.empty:
        return pd.DataFrame(columns=["datetime", "equity", "running_max", "drawdown"])
    df = equity_curve.copy()
    df["datetime"] = pd.to_datetime(df["datetime"], utc=True)
    df = df.sort_values("datetime")
    df["running_max"] = df["equity"].cummax()
    df["drawdown"] = df["equity"] / df["running_max"] - 1.0
    return df[["datetime", "equity", "running_max", "drawdown"]]


def max_drawdown_duration(drawdown_curve: pd.DataFrame) -> int:
    if drawdown_curve.empty or "drawdown" not in drawdown_curve:
        return 0
    durations = []
    current = 0
    for value in drawdown_curve["drawdown"].fillna(0):
        if value < 0:
            current += 1
        else:
            durations.append(current)
            current = 0
    durations.append(current)
    return int(max(durations) if durations else 0)
