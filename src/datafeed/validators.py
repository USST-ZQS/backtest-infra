from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd


REQUIRED_COLUMNS = ["datetime", "open", "high", "low", "close", "volume"]
OPTIONAL_COLUMNS = [
    "quote_volume",
    "trade_count",
    "taker_buy_base_volume",
    "taker_buy_quote_volume",
    "funding_rate",
    "open_interest",
    "open_interest_value",
    "mark_price",
    "index_price",
    "basis",
    "basis_rate",
    "return_1",
    "return_5",
    "return_20",
    "volatility_20",
    "volume_ma_20",
]


@dataclass
class DataValidationResult:
    ok: bool
    rows: int
    start: str | None = None
    end: str | None = None
    missing_required: list[str] = field(default_factory=list)
    missing_optional: list[str] = field(default_factory=list)
    null_counts: dict[str, int] = field(default_factory=dict)
    duplicate_datetimes: int = 0


def validate_crypto_dataframe(df: pd.DataFrame) -> DataValidationResult:
    missing_required = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    missing_optional = [c for c in OPTIONAL_COLUMNS if c not in df.columns]
    duplicate_datetimes = int(df["datetime"].duplicated().sum()) if "datetime" in df.columns else 0
    null_counts = {c: int(v) for c, v in df.isna().sum().items() if int(v) > 0}
    start = end = None
    if "datetime" in df.columns and len(df) > 0:
        dt = pd.to_datetime(df["datetime"], utc=True)
        start = str(dt.min())
        end = str(dt.max())
    return DataValidationResult(
        ok=not missing_required,
        rows=len(df),
        start=start,
        end=end,
        missing_required=missing_required,
        missing_optional=missing_optional,
        null_counts=null_counts,
        duplicate_datetimes=duplicate_datetimes,
    )


def require_columns(df: pd.DataFrame, columns: list[str]) -> None:
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")


def validate_ohlc_logic(df: pd.DataFrame) -> pd.DataFrame:
    if not {"open", "high", "low", "close"}.issubset(df.columns):
        return pd.DataFrame()
    mask = (df["high"] < df[["open", "close"]].max(axis=1)) | (df["low"] > df[["open", "close"]].min(axis=1)) | (df["high"] < df["low"])
    return df.loc[mask].copy()


def validate_positive_prices(df: pd.DataFrame) -> pd.DataFrame:
    cols = [c for c in ["open", "high", "low", "close", "mark_price", "index_price"] if c in df.columns]
    if not cols:
        return pd.DataFrame()
    mask = (df[cols] <= 0).any(axis=1)
    return df.loc[mask].copy()


def validate_non_negative_volume(df: pd.DataFrame) -> pd.DataFrame:
    cols = [c for c in ["volume", "quote_volume", "taker_buy_base_volume", "taker_buy_quote_volume"] if c in df.columns]
    if not cols:
        return pd.DataFrame()
    mask = (df[cols] < 0).any(axis=1)
    return df.loc[mask].copy()


def _interval_to_freq(interval: str) -> str:
    mapping = {"1m": "1min", "5m": "5min", "15m": "15min", "30m": "30min", "1h": "1h", "4h": "4h", "1d": "1D"}
    return mapping.get(interval, interval)


def detect_missing_bars(df: pd.DataFrame, interval: str) -> pd.DatetimeIndex:
    if df.empty or "datetime" not in df:
        return pd.DatetimeIndex([])
    dt = pd.to_datetime(df["datetime"], utc=True).sort_values().drop_duplicates()
    if len(dt) < 2:
        return pd.DatetimeIndex([])
    expected = pd.date_range(dt.iloc[0], dt.iloc[-1], freq=_interval_to_freq(interval), tz="UTC")
    return expected.difference(pd.DatetimeIndex(dt))


def validate_datetime_continuity(df: pd.DataFrame, interval: str) -> bool:
    return len(detect_missing_bars(df, interval)) == 0


def detect_extreme_returns(df: pd.DataFrame, threshold: float = 0.3) -> pd.DataFrame:
    if df.empty or "close" not in df:
        return pd.DataFrame()
    work = df.copy()
    work["return_check"] = pd.to_numeric(work["close"], errors="coerce").pct_change()
    return work.loc[work["return_check"].abs() > threshold].copy()


def detect_duplicate_conflicts(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty or "datetime" not in df:
        return pd.DataFrame()
    cols = [c for c in REQUIRED_COLUMNS if c in df.columns and c != "datetime"]
    dup = df[df["datetime"].duplicated(keep=False)].copy()
    if dup.empty or not cols:
        return dup
    conflict_times = []
    for dt, group in dup.groupby("datetime"):
        if group[cols].drop_duplicates().shape[0] > 1:
            conflict_times.append(dt)
    return dup[dup["datetime"].isin(conflict_times)].copy()


def validate_funding_rate(df: pd.DataFrame, abs_limit: float = 0.05) -> pd.DataFrame:
    if "funding_rate" not in df:
        return pd.DataFrame()
    rate = pd.to_numeric(df["funding_rate"], errors="coerce")
    return df.loc[rate.abs() > abs_limit].copy()


def validate_open_interest(df: pd.DataFrame) -> pd.DataFrame:
    if "open_interest" not in df:
        return pd.DataFrame()
    oi = pd.to_numeric(df["open_interest"], errors="coerce")
    return df.loc[oi < 0].copy()


def build_data_quality_report(df: pd.DataFrame, interval: str = "1h") -> dict:
    validation = validate_crypto_dataframe(df)
    missing_bars = detect_missing_bars(df, interval)
    ohlc_bad = validate_ohlc_logic(df)
    price_bad = validate_positive_prices(df)
    volume_bad = validate_non_negative_volume(df)
    extreme = detect_extreme_returns(df)
    conflicts = detect_duplicate_conflicts(df)
    funding_bad = validate_funding_rate(df)
    oi_bad = validate_open_interest(df)

    issue_count = (
        len(validation.missing_required) * 20
        + len(missing_bars)
        + validation.duplicate_datetimes * 2
        + len(ohlc_bad) * 3
        + len(price_bad) * 5
        + len(volume_bad) * 3
        + len(extreme) * 2
        + len(conflicts) * 4
        + len(funding_bad)
        + len(oi_bad)
    )
    denominator = max(validation.rows, 1)
    score = max(0.0, min(100.0, 100.0 - 100.0 * issue_count / denominator))
    return {
        "rows": validation.rows,
        "start": validation.start,
        "end": validation.end,
        "missing_required": validation.missing_required,
        "missing_optional": validation.missing_optional,
        "null_counts": validation.null_counts,
        "missing_bars_count": int(len(missing_bars)),
        "missing_bars": [str(x) for x in missing_bars[:200]],
        "duplicate_datetimes": validation.duplicate_datetimes,
        "duplicate_conflicts": int(len(conflicts)),
        "ohlc_error_count": int(len(ohlc_bad)),
        "positive_price_error_count": int(len(price_bad)),
        "negative_volume_count": int(len(volume_bad)),
        "extreme_return_count": int(len(extreme)),
        "funding_rate_error_count": int(len(funding_bad)),
        "open_interest_error_count": int(len(oi_bad)),
        "quality_score": float(round(score, 2)),
    }
