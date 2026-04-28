from __future__ import annotations

import pandas as pd


def monthly_returns_table(equity_curve: pd.DataFrame) -> pd.DataFrame:
    if equity_curve.empty:
        return pd.DataFrame()
    df = equity_curve.copy()
    df["datetime"] = pd.to_datetime(df["datetime"], utc=True)
    equity = df.sort_values("datetime").set_index("datetime")["equity"].astype(float)
    monthly = equity.resample("ME").last().pct_change().dropna()
    if monthly.empty:
        return pd.DataFrame()
    out = monthly.to_frame("return")
    out["year"] = out.index.year
    out["month"] = out.index.month
    return out.pivot(index="year", columns="month", values="return").fillna(0.0)
