from __future__ import annotations

import pandas as pd


FACTOR_COLUMNS = ["funding_rate", "open_interest", "basis_rate", "return_20", "volatility_20", "volume_ma_20"]


def factor_return_correlation(data: pd.DataFrame) -> pd.DataFrame:
    if data.empty or "close" not in data:
        return pd.DataFrame(columns=["factor", "correlation"])
    df = data.copy()
    df["future_return"] = df["close"].pct_change().shift(-1)
    rows = []
    for col in FACTOR_COLUMNS:
        if col in df:
            corr = df[col].corr(df["future_return"])
            rows.append({"factor": col, "correlation": float(corr) if pd.notna(corr) else 0.0})
    return pd.DataFrame(rows)
