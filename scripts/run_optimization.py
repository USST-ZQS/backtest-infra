from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.engine.optimizer import GridSearchOptimizer


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run grid-search parameter optimization.")
    parser.add_argument("--strategy", default="sma_cross", choices=["sma_cross", "rsi_mean_reversion", "breakout", "funding_filter", "multi_factor", "bollinger_mean_reversion", "atr_trend_breakout", "crypto_rotation"])
    parser.add_argument("--exchange", default="binance")
    parser.add_argument("--market", default="futures_um")
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--interval", default="1h")
    parser.add_argument("--start", dest="start_date", default=None)
    parser.add_argument("--end", dest="end_date", default=None)
    parser.add_argument("--cash", dest="initial_cash", type=float, default=None)
    parser.add_argument("--fast-periods", nargs="*", type=int, default=[5, 10, 20, 30])
    parser.add_argument("--slow-periods", nargs="*", type=int, default=[50, 100, 150, 200])
    parser.add_argument("--rsi-periods", nargs="*", type=int, default=[10, 14, 21])
    parser.add_argument("--oversolds", nargs="*", type=float, default=[25, 30, 35])
    parser.add_argument("--overboughts", nargs="*", type=float, default=[65, 70, 75])
    return parser.parse_args()


def build_grid(args: argparse.Namespace) -> dict:
    if args.strategy in {"sma_cross", "funding_filter"}:
        return {"fast_period": args.fast_periods, "slow_period": args.slow_periods}
    if args.strategy == "rsi_mean_reversion":
        return {"rsi_period": args.rsi_periods, "oversold": args.oversolds, "overbought": args.overboughts}
    if args.strategy == "breakout":
        return {"lookback": [24, 48, 72], "exit_lookback": [12, 24, 48]}
    return {"buy_threshold": [0.5, 1.0, 1.5], "sell_threshold": [-0.5, -1.0, -1.5]}


def main() -> None:
    args = parse_args()
    optimizer = GridSearchOptimizer()
    result = optimizer.run(
        strategy_name=args.strategy,
        param_grid=build_grid(args),
        symbols=args.symbol,
        exchange=args.exchange,
        market=args.market,
        interval=args.interval,
        start_date=args.start_date,
        end_date=args.end_date,
        initial_cash=args.initial_cash,
    )
    print(result.head(10).to_string(index=False))
    print(f"Saved optimization CSV under {ROOT / 'reports_output'}")


if __name__ == "__main__":
    main()
