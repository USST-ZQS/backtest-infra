from __future__ import annotations

from src.engine.cerebro_runner import BacktestRunner


def main() -> None:
    runner = BacktestRunner()
    result = runner.run(strategy_name="sma_cross", symbols="BTCUSDT", save=True)
    print(result["metrics"])


if __name__ == "__main__":
    main()
