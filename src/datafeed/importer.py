from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

import pandas as pd

from src.datafeed.parquet_loader import normalize_crypto_dataframe
from src.datafeed.validators import OPTIONAL_COLUMNS, REQUIRED_COLUMNS, build_data_quality_report
from src.settings import resolve_path


FIELD_ALIASES = {
    "datetime": {"timestamp", "time", "open_time", "opentime", "datetime", "date", "dt", "start_time"},
    "open": {"o", "open", "Open"},
    "high": {"h", "high", "High"},
    "low": {"l", "low", "Low"},
    "close": {"c", "close", "Close", "last"},
    "volume": {"v", "volume", "Volume", "base_volume"},
    "quote_volume": {"quoteVolume", "quote_volume", "quotevolume", "QuoteVolume"},
    "trade_count": {"numberOfTrades", "trade_count", "trades", "count", "num_trades"},
    "taker_buy_base_volume": {"takerBuyBaseVolume", "taker_buy_base_volume", "taker_buy_base"},
    "taker_buy_quote_volume": {"takerBuyQuoteVolume", "taker_buy_quote_volume", "taker_buy_quote"},
    "funding_rate": {"fundingRate", "funding_rate", "funding"},
    "open_interest": {"openInterest", "open_interest", "oi"},
    "open_interest_value": {"openInterestValue", "open_interest_value", "oi_value"},
    "mark_price": {"markPrice", "mark_price", "mark"},
    "index_price": {"indexPrice", "index_price", "index"},
    "basis": {"basis"},
    "basis_rate": {"basisRate", "basis_rate"},
    "return_1": {"return_1", "ret_1"},
    "return_5": {"return_5", "ret_5"},
    "return_20": {"return_20", "ret_20"},
    "volatility_20": {"volatility_20", "vol_20"},
    "volume_ma_20": {"volume_ma_20", "vol_ma_20"},
}


@dataclass
class ImportReport:
    rows: int
    columns: list[str]
    inferred_mapping: dict[str, str]
    missing_required: list[str]
    quality_score: float
    warnings: list[str]


def read_uploaded_file(file: str | Path | BinaryIO) -> pd.DataFrame:
    """Read a local/uploaded CSV, XLSX, or Parquet file into a dataframe."""

    name = getattr(file, "name", str(file)).lower()
    if name.endswith(".csv"):
        return pd.read_csv(file)
    if name.endswith(".xlsx") or name.endswith(".xls"):
        return pd.read_excel(file)
    if name.endswith(".parquet"):
        return pd.read_parquet(file)
    raise ValueError("仅支持 CSV、Excel 和 Parquet 文件。")


def infer_datetime_column(df: pd.DataFrame) -> str | None:
    for target in FIELD_ALIASES["datetime"]:
        for col in df.columns:
            if str(col).strip() == target or str(col).strip().lower() == target.lower():
                return col
    for col in df.columns:
        lowered = str(col).lower()
        if "time" in lowered or "date" in lowered:
            return col
    return None


def infer_crypto_schema(df: pd.DataFrame) -> dict[str, str]:
    """Infer canonical field -> uploaded column mapping."""

    mapping: dict[str, str] = {}
    lower_to_col = {str(c).strip().lower(): c for c in df.columns}
    for canonical, aliases in FIELD_ALIASES.items():
        for alias in aliases | {canonical}:
            col = lower_to_col.get(str(alias).lower())
            if col is not None:
                mapping[canonical] = col
                break
    dt = infer_datetime_column(df)
    if dt is not None:
        mapping["datetime"] = dt
    return mapping


def normalize_uploaded_crypto_data(df: pd.DataFrame, mapping: dict[str, str] | None = None, timezone: str = "UTC") -> pd.DataFrame:
    mapping = mapping or infer_crypto_schema(df)
    renamed: dict[str, str] = {source: target for target, source in mapping.items() if source in df.columns}
    work = df.rename(columns=renamed).copy()
    keep = [c for c in REQUIRED_COLUMNS + OPTIONAL_COLUMNS if c in work.columns]
    work = work[keep]
    if "datetime" not in work:
        raise ValueError("无法识别时间列，请手动映射 datetime 字段。")
    work["datetime"] = pd.to_datetime(work["datetime"], utc=False, errors="coerce")
    if work["datetime"].dt.tz is None:
        work["datetime"] = work["datetime"].dt.tz_localize(timezone).dt.tz_convert("UTC")
    else:
        work["datetime"] = work["datetime"].dt.tz_convert("UTC")
    return normalize_crypto_dataframe(work)


def save_standard_parquet(
    df: pd.DataFrame,
    exchange: str,
    market: str,
    symbol: str,
    interval: str,
    data_root: str | Path = "data/processed",
) -> Path:
    root = resolve_path(data_root)
    path = root / f"exchange={exchange}" / f"market={market}" / f"symbol={symbol}" / f"interval={interval}" / "dataset.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)
    return path


def preview_import_report(df: pd.DataFrame, interval: str = "1h") -> ImportReport:
    mapping = infer_crypto_schema(df)
    canonical = normalize_uploaded_crypto_data(df, mapping) if set(REQUIRED_COLUMNS).issubset(mapping.keys()) else pd.DataFrame()
    quality = build_data_quality_report(canonical, interval) if not canonical.empty else {"quality_score": 0.0}
    missing_required = [c for c in REQUIRED_COLUMNS if c not in mapping]
    warnings = []
    if missing_required:
        warnings.append(f"缺少必需字段映射: {missing_required}")
    return ImportReport(
        rows=len(df),
        columns=[str(c) for c in df.columns],
        inferred_mapping={k: str(v) for k, v in mapping.items()},
        missing_required=missing_required,
        quality_score=float(quality.get("quality_score", 0.0)),
        warnings=warnings,
    )
