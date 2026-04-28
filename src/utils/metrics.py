from __future__ import annotations

import numpy as np
import pandas as pd


def safe_div(numerator: float, denominator: float, default: float = 0.0) -> float:
    if denominator in (0, 0.0) or pd.isna(denominator):
        return default
    return float(numerator / denominator)


def consecutive_counts(values: list[bool]) -> tuple[int, int]:
    max_true = max_false = cur_true = cur_false = 0
    for value in values:
        if value:
            cur_true += 1
            cur_false = 0
        else:
            cur_false += 1
            cur_true = 0
        max_true = max(max_true, cur_true)
        max_false = max(max_false, cur_false)
    return max_true, max_false


def annualization_factor(index: pd.DatetimeIndex) -> float:
    if len(index) < 2:
        return 365.0
    seconds = np.median(np.diff(index.view("int64"))) / 1_000_000_000
    if seconds <= 0:
        return 365.0
    return 365.0 * 24.0 * 3600.0 / seconds
