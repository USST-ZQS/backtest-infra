from __future__ import annotations

import pandas as pd


class DataAligner:
    """Align multiple symbol dataframes on UTC datetime."""

    def __init__(self, method: str = "inner"):
        if method not in {"inner", "outer"}:
            raise ValueError("method must be 'inner' or 'outer'")
        self.method = method

    def align(self, frames: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
        if not frames:
            return {}
        indexed = {}
        for symbol, df in frames.items():
            work = df.copy()
            work["datetime"] = pd.to_datetime(work["datetime"], utc=True)
            indexed[symbol] = work.set_index("datetime").sort_index()

        if self.method == "inner":
            common_index = None
            for df in indexed.values():
                common_index = df.index if common_index is None else common_index.intersection(df.index)
            return {symbol: df.loc[common_index].reset_index() for symbol, df in indexed.items()}

        union_index = None
        for df in indexed.values():
            union_index = df.index if union_index is None else union_index.union(df.index)
        return {symbol: df.reindex(union_index).ffill().reset_index() for symbol, df in indexed.items()}
