from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.datafeed.validators import OPTIONAL_COLUMNS, REQUIRED_COLUMNS, require_columns, validate_crypto_dataframe
from src.settings import get_project_root, resolve_path


class ParquetDataLoader:
    """Load unified crypto parquet datasets from partition-style paths."""

    def __init__(self, data_root: str | Path = "data/processed"):
        self.data_root = resolve_path(data_root)

    def dataset_path(self, exchange: str, market: str, symbol: str, interval: str) -> Path:
        return (
            self.data_root
            / f"exchange={exchange}"
            / f"market={market}"
            / f"symbol={symbol}"
            / f"interval={interval}"
            / "dataset.parquet"
        )

    def load_symbol_data(
        self,
        exchange: str = "binance",
        market: str = "futures_um",
        symbol: str = "BTCUSDT",
        interval: str = "1h",
        start_date: str | None = None,
        end_date: str | None = None,
        set_index: bool = False,
    ) -> pd.DataFrame:
        path = self.dataset_path(exchange, market, symbol, interval)
        if not path.exists():
            raise FileNotFoundError(f"Parquet dataset not found: {path}")
        df = pd.read_parquet(path)
        df = normalize_crypto_dataframe(df, start_date=start_date, end_date=end_date)
        df.attrs.update({"exchange": exchange, "market": market, "symbol": symbol, "interval": interval, "path": str(path)})
        if set_index:
            df = to_backtrader_frame(df)
        return df

    def load_multi_symbol_data(
        self,
        symbols: list[str],
        exchange: str = "binance",
        market: str = "futures_um",
        interval: str = "1h",
        start_date: str | None = None,
        end_date: str | None = None,
        set_index: bool = False,
    ) -> dict[str, pd.DataFrame]:
        return {
            symbol: self.load_symbol_data(
                exchange=exchange,
                market=market,
                symbol=symbol,
                interval=interval,
                start_date=start_date,
                end_date=end_date,
                set_index=set_index,
            )
            for symbol in symbols
        }

    def available_exchanges(self) -> list[str]:
        return _partition_values(self.data_root, "exchange")

    def available_markets(self, exchange: str) -> list[str]:
        return _partition_values(self.data_root / f"exchange={exchange}", "market")

    def available_symbols(self, exchange: str, market: str) -> list[str]:
        return _partition_values(self.data_root / f"exchange={exchange}" / f"market={market}", "symbol")

    def available_intervals(self, exchange: str, market: str, symbol: str) -> list[str]:
        return _partition_values(
            self.data_root / f"exchange={exchange}" / f"market={market}" / f"symbol={symbol}",
            "interval",
        )


def _partition_values(path: Path, key: str) -> list[str]:
    if not path.exists():
        return []
    prefix = f"{key}="
    return sorted(p.name.split("=", 1)[1] for p in path.iterdir() if p.is_dir() and p.name.startswith(prefix))


def normalize_crypto_dataframe(
    df: pd.DataFrame,
    start_date: str | None = None,
    end_date: str | None = None,
) -> pd.DataFrame:
    df = df.copy()
    require_columns(df, REQUIRED_COLUMNS)
    df["datetime"] = pd.to_datetime(df["datetime"], utc=True)
    df = df.sort_values("datetime").drop_duplicates("datetime", keep="last")

    start = pd.Timestamp(start_date, tz="UTC") if start_date else None
    end = pd.Timestamp(end_date, tz="UTC") if end_date else None
    if start is not None:
        df = df[df["datetime"] >= start]
    if end is not None:
        df = df[df["datetime"] <= end]

    numeric_columns = [c for c in REQUIRED_COLUMNS + OPTIONAL_COLUMNS if c != "datetime" and c in df.columns]
    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce").astype(float)

    # Required OHLCV rows with nulls cannot be consumed safely by Backtrader.
    df = df.dropna(subset=["open", "high", "low", "close", "volume"])
    df = df.reset_index(drop=True)

    validation = validate_crypto_dataframe(df)
    if not validation.ok:
        raise ValueError(f"Invalid crypto dataframe: {validation}")
    return df


def to_backtrader_frame(df: pd.DataFrame) -> pd.DataFrame:
    bt_df = df.copy()
    bt_df["datetime"] = pd.to_datetime(bt_df["datetime"], utc=True)
    # Backtrader works most reliably with a tz-naive datetime index. The values
    # remain UTC by convention and the public dataframe keeps UTC timestamps.
    bt_df.index = bt_df["datetime"].dt.tz_convert("UTC").dt.tz_localize(None)
    bt_df = bt_df.drop(columns=["datetime"])
    bt_df.index.name = "datetime"
    return bt_df


def default_data_root() -> Path:
    return get_project_root() / "data" / "processed"
