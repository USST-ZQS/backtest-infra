from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def generate_sample_data(
    exchange: str = "binance",
    market: str = "futures_um",
    symbol: str = "BTCUSDT",
    interval: str = "1h",
    start: str = "2023-01-01",
    end: str = "2023-03-01",
    seed: int = 42,
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dt = pd.date_range(start=start, end=end, freq=interval_to_freq(interval), tz="UTC")
    n = len(dt)
    drift = 0.00008
    vol = 0.018 if interval.endswith("h") else 0.004
    returns = rng.normal(drift, vol, n)
    close = 16500 * np.exp(np.cumsum(returns))
    open_ = np.r_[close[0], close[:-1]]
    spread = np.maximum(np.abs(rng.normal(0.0015, 0.0006, n)), 0.0002)
    high = np.maximum(open_, close) * (1 + spread)
    low = np.minimum(open_, close) * (1 - spread)
    volume = rng.lognormal(mean=4.8, sigma=0.45, size=n)
    quote_volume = volume * close
    funding_rate = rng.normal(0.00002, 0.00009, n)
    open_interest = 80000 + np.cumsum(rng.normal(0, 85, n))
    mark_price = close * (1 + rng.normal(0, 0.00015, n))
    index_price = close * (1 + rng.normal(0, 0.00012, n))
    basis = mark_price - index_price
    df = pd.DataFrame(
        {
            "datetime": dt,
            "open": open_,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
            "quote_volume": quote_volume,
            "trade_count": rng.integers(500, 5000, n),
            "taker_buy_base_volume": volume * rng.uniform(0.42, 0.58, n),
            "taker_buy_quote_volume": quote_volume * rng.uniform(0.42, 0.58, n),
            "funding_rate": funding_rate,
            "open_interest": open_interest,
            "open_interest_value": open_interest * close,
            "mark_price": mark_price,
            "index_price": index_price,
            "basis": basis,
            "basis_rate": basis / index_price,
        }
    )
    df["return_1"] = df["close"].pct_change(1).fillna(0.0)
    df["return_5"] = df["close"].pct_change(5).fillna(0.0)
    df["return_20"] = df["close"].pct_change(20).fillna(0.0)
    df["volatility_20"] = df["return_1"].rolling(20).std().fillna(0.0)
    df["volume_ma_20"] = df["volume"].rolling(20).mean().bfill()

    out = ROOT / "data" / "processed" / f"exchange={exchange}" / f"market={market}" / f"symbol={symbol}" / f"interval={interval}" / "dataset.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, index=False)
    sample_out = ROOT / "data" / "sample" / f"{symbol}_{interval}_sample.parquet"
    sample_out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(sample_out, index=False)
    print(f"Wrote {len(df)} rows to {out}")
    print(f"Wrote sample copy to {sample_out}")
    return df


def interval_to_freq(interval: str) -> str:
    mapping = {"1m": "1min", "5m": "5min", "15m": "15min", "1h": "1h", "4h": "4h", "1d": "1D"}
    return mapping.get(interval, interval)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate deterministic BTCUSDT sample parquet data.")
    parser.add_argument("--exchange", default="binance")
    parser.add_argument("--market", default="futures_um")
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--interval", default="1h")
    parser.add_argument("--start", default="2023-01-01")
    parser.add_argument("--end", default="2023-03-01")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    generate_sample_data(**vars(args))


if __name__ == "__main__":
    main()
