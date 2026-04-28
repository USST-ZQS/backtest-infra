from __future__ import annotations

import itertools
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.settings import ensure_backtrader_on_path

ensure_backtrader_on_path()

import backtrader as bt

from src.analyzers.drawdown import calculate_drawdown_curve
from src.analyzers.performance import calculate_performance_metrics
from src.analyzers.trade_analyzer import calculate_trade_metrics
from src.datafeed.crypto_pandas_feed import CryptoPandasData
from src.datafeed.parquet_loader import ParquetDataLoader, to_backtrader_frame
from src.datafeed.validators import build_data_quality_report
from src.engine.broker_config import configure_broker
from src.engine.exchange_specs import get_default_margin_params, get_funding_interval
from src.engine.risk_manager import RiskManager
from src.engine.slippage import build_slippage_model
from src.reports.report_builder import ReportBuilder
from src.reports.run_registry import RunRegistry
from src.settings import load_config
from src.strategies import STRATEGY_REGISTRY


class BacktestRunner:
    """Unified entry point for local Backtrader research runs."""

    def __init__(
        self,
        config_path: str | Path | None = None,
        config: dict[str, Any] | None = None,
        data_root: str | Path | None = None,
        output_root: str | Path | None = None,
    ):
        self.config = config or load_config(config_path)
        self.data_root = data_root or self.config.get("data", {}).get("root", "data/processed")
        self.loader = ParquetDataLoader(self.data_root)
        self.report_builder = ReportBuilder(output_root)
        registry_path = (Path(output_root) / "run_registry.jsonl") if output_root else None
        self.run_registry = RunRegistry(registry_path)

    def run(
        self,
        strategy_name: str = "sma_cross",
        symbols: str | list[str] = "BTCUSDT",
        exchange: str = "binance",
        market: str = "futures_um",
        interval: str = "1h",
        start_date: str | None = None,
        end_date: str | None = None,
        initial_cash: float | None = None,
        commission: float | None = None,
        slippage: float | None = None,
        slippage_mode: str = "fixed_pct",
        leverage: float | None = None,
        margin_mode: str = "cross",
        liquidation_enabled: bool = False,
        strategy_params: dict[str, Any] | None = None,
        risk_params: dict[str, Any] | None = None,
        save: bool = True,
        run_id: str | None = None,
    ) -> dict[str, Any]:
        if strategy_name not in STRATEGY_REGISTRY:
            raise ValueError(f"Unknown strategy '{strategy_name}'. Available: {list(STRATEGY_REGISTRY)}")

        symbol_list = [symbols] if isinstance(symbols, str) else list(symbols)
        run_id = run_id or self._make_run_id(strategy_name, symbol_list, interval)
        cerebro = bt.Cerebro(stdstats=False)
        broker_info = configure_broker(cerebro, self.config, exchange, market, initial_cash, commission, slippage)
        margin_params = get_default_margin_params(exchange, market)
        leverage = float(leverage if leverage is not None else margin_params["default_leverage"])
        maintenance_margin_rate = float(margin_params["maintenance_margin_rate"])
        funding_interval_hours = get_funding_interval(exchange, market)
        slippage_model = build_slippage_model(slippage_mode, broker_info["slippage"])

        raw_data: dict[str, pd.DataFrame] = {}
        data_quality: dict[str, dict] = {}
        for symbol in symbol_list:
            df = self.loader.load_symbol_data(
                exchange=exchange,
                market=market,
                symbol=symbol,
                interval=interval,
                start_date=start_date,
                end_date=end_date,
                set_index=False,
            )
            raw_data[symbol] = df
            data_quality[symbol] = build_data_quality_report(df, interval)
            feed = CryptoPandasData(dataname=to_backtrader_frame(df), name=symbol)
            cerebro.adddata(feed, name=symbol)

        merged_risk = dict(self.config.get("risk", {}))
        merged_risk.update(risk_params or {})
        if initial_cash is not None:
            merged_risk["initial_cash"] = initial_cash
        else:
            merged_risk.setdefault("initial_cash", broker_info["initial_cash"])
        risk_manager = RiskManager(**merged_risk)

        params = dict(strategy_params or {})
        params["risk_manager"] = risk_manager
        params["slippage_model"] = slippage_model
        params["funding_interval_hours"] = funding_interval_hours
        params["leverage"] = leverage
        params["margin_mode"] = margin_mode
        params["maintenance_margin_rate"] = maintenance_margin_rate
        params["liquidation_enabled"] = liquidation_enabled
        cerebro.addstrategy(STRATEGY_REGISTRY[strategy_name], **params)
        cerebro.addanalyzer(bt.analyzers.DrawDown, _name="bt_drawdown")
        cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name="bt_trades")

        strategies = cerebro.run(runonce=False)
        strategy = strategies[0]
        equity_curve = pd.DataFrame(strategy.equity_curve)
        if not equity_curve.empty:
            equity_curve["datetime"] = pd.to_datetime(equity_curve["datetime"], utc=True)
        trades = pd.DataFrame(strategy.trade_records)
        orders = pd.DataFrame(strategy.order_records)
        funding_records = pd.DataFrame(strategy.funding_records)
        liquidation_records = pd.DataFrame(strategy.liquidation_records)
        drawdown_curve = calculate_drawdown_curve(equity_curve)
        benchmark = self._buy_and_hold_benchmark(raw_data[symbol_list[0]], broker_info["initial_cash"]) if raw_data else pd.DataFrame()

        metrics = {}
        metrics.update(calculate_performance_metrics(equity_curve))
        metrics.update(calculate_trade_metrics(trades, orders=orders, equity_curve=equity_curve))
        metrics["final_value"] = float(cerebro.broker.getvalue())
        metrics["initial_cash"] = broker_info["initial_cash"]
        metrics["total_return_bt"] = (metrics["final_value"] / broker_info["initial_cash"] - 1.0) if broker_info["initial_cash"] else 0.0
        metrics.update(self._funding_metrics(funding_records))
        metrics["liquidation_count"] = float(len(liquidation_records))
        metrics["max_leverage_used"] = self._max_leverage_used(equity_curve)
        symbol_metrics = self._symbol_metrics(trades, orders, funding_records)

        result = {
            "run_id": run_id,
            "strategy": strategy_name,
            "symbols": symbol_list,
            "exchange": exchange,
            "market": market,
            "interval": interval,
            "metrics": metrics,
            "equity_curve": equity_curve.to_dict("records"),
            "drawdown_curve": drawdown_curve.to_dict("records"),
            "benchmark": benchmark.to_dict("records"),
            "trades": trades.to_dict("records"),
            "orders": orders.to_dict("records"),
            "funding_records": funding_records.to_dict("records"),
            "liquidation_records": liquidation_records.to_dict("records"),
            "risk_rejections": strategy.risk_rejections,
            "symbol_metrics": symbol_metrics,
            "data_quality": data_quality,
            "raw_data": raw_data,
            "config": {
                "broker": broker_info,
                "strategy_params": params_without_objects(params),
                "risk_params": merged_risk,
                "start_date": start_date,
                "end_date": end_date,
                "leverage": leverage,
                "margin_mode": margin_mode,
                "liquidation_enabled": liquidation_enabled,
                "slippage_mode": slippage_mode,
            },
        }
        if save:
            result["artifacts"] = self.report_builder.save(result)
            self.run_registry.append(
                {
                    "run_id": run_id,
                    "strategy": strategy_name,
                    "symbols": symbol_list,
                    "exchange": exchange,
                    "market": market,
                    "interval": interval,
                    "start_date": start_date,
                    "end_date": end_date,
                    "finished_at": datetime.now(timezone.utc).isoformat(),
                    "status": "success",
                    "final_value": metrics.get("final_value", 0.0),
                    "total_return": metrics.get("total_return", 0.0),
                    "max_drawdown": metrics.get("max_drawdown", 0.0),
                    "Sharpe Ratio": metrics.get("Sharpe Ratio", 0.0),
                    "output_dir": result["artifacts"].get("output_dir"),
                    "error_message": "",
                }
            )
        return result

    def optimize(
        self,
        strategy_name: str,
        param_grid: dict[str, list[Any]],
        **run_kwargs,
    ) -> pd.DataFrame:
        rows = []
        keys = list(param_grid)
        for values in itertools.product(*[param_grid[k] for k in keys]):
            params = dict(zip(keys, values))
            result = self.run(strategy_name=strategy_name, strategy_params=params, save=False, **run_kwargs)
            row = dict(params)
            row.update(result["metrics"])
            rows.append(row)
        return pd.DataFrame(rows).sort_values("Sharpe Ratio", ascending=False)

    @staticmethod
    def _buy_and_hold_benchmark(data: pd.DataFrame, initial_cash: float) -> pd.DataFrame:
        if data.empty:
            return pd.DataFrame()
        df = data[["datetime", "close"]].copy()
        first = float(df["close"].iloc[0])
        if first <= 0:
            return pd.DataFrame()
        df["equity"] = initial_cash * df["close"].astype(float) / first
        return df[["datetime", "equity"]]

    @staticmethod
    def _make_run_id(strategy_name: str, symbols: list[str], interval: str) -> str:
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        return f"{ts}_{strategy_name}_{'-'.join(symbols)}_{interval}"

    @staticmethod
    def _funding_metrics(funding_records: pd.DataFrame) -> dict[str, float]:
        if funding_records.empty or "funding_payment" not in funding_records:
            return {"funding_cost": 0.0, "funding_income": 0.0, "net_funding": 0.0}
        payments = pd.to_numeric(funding_records["funding_payment"], errors="coerce").fillna(0.0)
        return {
            "funding_cost": float(abs(payments[payments < 0].sum())),
            "funding_income": float(payments[payments > 0].sum()),
            "net_funding": float(payments.sum()),
        }

    @staticmethod
    def _max_leverage_used(equity_curve: pd.DataFrame) -> float:
        if equity_curve.empty or "equity" not in equity_curve:
            return 0.0
        notional_cols = [c for c in equity_curve.columns if c.endswith("_notional")]
        if not notional_cols:
            return 0.0
        leverage = equity_curve[notional_cols].sum(axis=1) / equity_curve["equity"].replace(0, pd.NA)
        return float(leverage.fillna(0.0).max())

    @staticmethod
    def _symbol_metrics(trades: pd.DataFrame, orders: pd.DataFrame, funding_records: pd.DataFrame) -> list[dict[str, Any]]:
        symbols = sorted(set(trades.get("symbol", pd.Series(dtype=str)).dropna().tolist()) | set(orders.get("symbol", pd.Series(dtype=str)).dropna().tolist()))
        rows = []
        for symbol in symbols:
            t = trades[trades["symbol"] == symbol] if not trades.empty and "symbol" in trades else pd.DataFrame()
            o = orders[orders["symbol"] == symbol] if not orders.empty and "symbol" in orders else pd.DataFrame()
            f = funding_records[funding_records["symbol"] == symbol] if not funding_records.empty and "symbol" in funding_records else pd.DataFrame()
            tm = calculate_trade_metrics(t, orders=o)
            rows.append(
                {
                    "symbol": symbol,
                    "total_trades": tm.get("total_trades", 0.0),
                    "win_rate": tm.get("win_rate", 0.0),
                    "total_commission": tm.get("total_commission", 0.0),
                    "turnover": tm.get("turnover", 0.0),
                    "funding_cost": abs(float(f.get("funding_payment", pd.Series(dtype=float))[f.get("funding_payment", pd.Series(dtype=float)) < 0].sum())) if not f.empty and "funding_payment" in f else 0.0,
                }
            )
        return rows


def params_without_objects(params: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in params.items() if isinstance(v, (str, int, float, bool, list, tuple, dict, type(None)))}
