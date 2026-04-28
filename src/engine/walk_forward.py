from __future__ import annotations

from datetime import timedelta
from typing import Any

import pandas as pd

from src.engine.cerebro_runner import BacktestRunner


def split_walk_forward_periods(start_date: str, end_date: str, train_days: int, test_days: int, step_days: int) -> list[dict[str, pd.Timestamp]]:
    start = pd.Timestamp(start_date, tz="UTC")
    end = pd.Timestamp(end_date, tz="UTC")
    periods = []
    cursor = start
    while cursor + pd.Timedelta(days=train_days + test_days) <= end:
        train_start = cursor
        train_end = cursor + pd.Timedelta(days=train_days)
        test_start = train_end
        test_end = test_start + pd.Timedelta(days=test_days)
        periods.append({"train_start": train_start, "train_end": train_end, "test_start": test_start, "test_end": test_end})
        cursor = cursor + pd.Timedelta(days=step_days)
    return periods


def composite_score(metrics: dict[str, float]) -> float:
    sharpe = float(metrics.get("Sharpe Ratio", 0.0))
    calmar = float(metrics.get("Calmar Ratio", 0.0))
    total_return = float(metrics.get("total_return", 0.0))
    max_dd = abs(float(metrics.get("max_drawdown", 0.0)))
    turnover_penalty = min(float(metrics.get("turnover", 0.0)) / max(float(metrics.get("initial_cash", 1.0)), 1.0), 10.0) * 0.01
    score = sharpe * 0.4 + calmar * 0.3 + total_return * 0.2 - max_dd * 0.1 - turnover_penalty
    if float(metrics.get("total_trades", 0.0)) < 3:
        score -= 1.0
    if max_dd > 0.35:
        score -= 1.0
    return float(score)


def metric_score(metrics: dict[str, float], metric: str) -> float:
    if metric in {"综合评分", "composite"}:
        return composite_score(metrics)
    if metric in {"最大回撤", "max_drawdown"}:
        return -abs(float(metrics.get("max_drawdown", 0.0)))
    mapping = {"夏普比率": "Sharpe Ratio", "累计收益": "total_return", "Calmar": "Calmar Ratio"}
    return float(metrics.get(mapping.get(metric, metric), 0.0))


def run_walk_forward(
    strategy_name: str,
    param_grid: dict[str, list[Any]],
    symbols: str | list[str],
    interval: str,
    start_date: str,
    end_date: str,
    train_days: int = 30,
    test_days: int = 14,
    step_days: int = 14,
    metric: str = "Sharpe Ratio",
    runner: BacktestRunner | None = None,
    **kwargs,
) -> pd.DataFrame:
    runner = runner or BacktestRunner()
    rows = []
    for i, window in enumerate(split_walk_forward_periods(start_date, end_date, train_days, test_days, step_days), start=1):
        train = runner.optimize(
            strategy_name=strategy_name,
            param_grid=param_grid,
            symbols=symbols,
            interval=interval,
            start_date=str(window["train_start"].date()),
            end_date=str(window["train_end"].date()),
            **kwargs,
        )
        if train.empty:
            continue
        train["score"] = train.apply(lambda r: metric_score(r.to_dict(), metric), axis=1)
        best = train.sort_values("score", ascending=False).iloc[0].to_dict()
        params = {k: best[k] for k in param_grid if k in best}
        test = runner.run(
            strategy_name=strategy_name,
            strategy_params=params,
            symbols=symbols,
            interval=interval,
            start_date=str(window["test_start"].date()),
            end_date=str(window["test_end"].date()),
            save=False,
            **kwargs,
        )
        test_metrics = test["metrics"]
        row = {
            "window": i,
            "train_start": str(window["train_start"].date()),
            "train_end": str(window["train_end"].date()),
            "test_start": str(window["test_start"].date()),
            "test_end": str(window["test_end"].date()),
            "best_params": params,
            "train_score": best.get("score", 0.0),
            "train_total_return": best.get("total_return", 0.0),
            "test_total_return": test_metrics.get("total_return", 0.0),
            "test_sharpe": test_metrics.get("Sharpe Ratio", 0.0),
            "test_max_drawdown": test_metrics.get("max_drawdown", 0.0),
            "overfit_risk": "高" if best.get("total_return", 0.0) > 0 and test_metrics.get("total_return", 0.0) < 0 else "正常",
        }
        rows.append(row)
    return pd.DataFrame(rows)
