from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.engine.cerebro_runner import BacktestRunner


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a local crypto Backtrader backtest.")
    parser.add_argument("--strategy", default="sma_cross", choices=["sma_cross", "rsi_mean_reversion", "breakout", "funding_filter", "multi_factor", "bollinger_mean_reversion", "atr_trend_breakout", "crypto_rotation"])
    parser.add_argument("--exchange", default="binance")
    parser.add_argument("--market", default="futures_um")
    parser.add_argument("--symbol", default="BTCUSDT", help="Single symbol or comma-separated symbols.")
    parser.add_argument("--interval", default="1h")
    parser.add_argument("--start", dest="start_date", default=None)
    parser.add_argument("--end", dest="end_date", default=None)
    parser.add_argument("--cash", dest="initial_cash", type=float, default=None)
    parser.add_argument("--commission", type=float, default=None)
    parser.add_argument("--slippage", type=float, default=None)
    parser.add_argument("--slippage-mode", default="fixed_pct", choices=["fixed_pct", "volatility", "volume_impact", "composite"])
    parser.add_argument("--leverage", type=float, default=None)
    parser.add_argument("--liquidation-enabled", action="store_true")
    parser.add_argument("--fast-period", type=int, default=None)
    parser.add_argument("--slow-period", type=int, default=None)
    parser.add_argument("--rsi-period", type=int, default=None)
    parser.add_argument("--oversold", type=float, default=None)
    parser.add_argument("--overbought", type=float, default=None)
    parser.add_argument("--lookback", type=int, default=None)
    parser.add_argument("--exit-lookback", type=int, default=None)
    parser.add_argument("--funding-threshold", type=float, default=None)
    parser.add_argument("--buy-threshold", type=float, default=None)
    parser.add_argument("--sell-threshold", type=float, default=None)
    return parser.parse_args()


def build_strategy_params(args: argparse.Namespace) -> dict:
    mapping = {
        "fast_period": args.fast_period,
        "slow_period": args.slow_period,
        "rsi_period": args.rsi_period,
        "oversold": args.oversold,
        "overbought": args.overbought,
        "lookback": args.lookback,
        "exit_lookback": args.exit_lookback,
        "funding_threshold": args.funding_threshold,
        "buy_threshold": args.buy_threshold,
        "sell_threshold": args.sell_threshold,
    }
    return {k: v for k, v in mapping.items() if v is not None}


def main() -> None:
    args = parse_args()
    symbols = [s.strip() for s in args.symbol.split(",") if s.strip()]
    runner = BacktestRunner()
    result = runner.run(
        strategy_name=args.strategy,
        exchange=args.exchange,
        market=args.market,
        symbols=symbols,
        interval=args.interval,
        start_date=args.start_date,
        end_date=args.end_date,
        initial_cash=args.initial_cash,
        commission=args.commission,
        slippage=args.slippage,
        slippage_mode=args.slippage_mode,
        leverage=args.leverage,
        liquidation_enabled=args.liquidation_enabled,
        strategy_params=build_strategy_params(args),
        save=True,
    )
    print("Backtest completed")
    print(f"Run ID: {result['run_id']}")
    print(f"Final value: {result['metrics'].get('final_value', 0):,.2f}")
    print(f"Total return: {result['metrics'].get('total_return', 0):.2%}")
    print(f"Max drawdown: {result['metrics'].get('max_drawdown', 0):.2%}")
    print(f"Sharpe: {result['metrics'].get('Sharpe Ratio', 0):.4f}")
    print(f"Report: {result.get('artifacts', {}).get('html')}")


if __name__ == "__main__":
    main()
