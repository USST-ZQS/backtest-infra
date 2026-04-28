from __future__ import annotations

from typing import Any


METRIC_NAME_ZH = {
    "total_return": "累计收益率",
    "annual_return": "年化收益率",
    "CAGR": "复合年化收益率",
    "daily_return_mean": "日均收益率",
    "daily_return_std": "日收益波动",
    "max_drawdown": "最大回撤",
    "max_drawdown_duration": "最长回撤周期",
    "volatility": "年化波动率",
    "downside_volatility": "下行波动率",
    "VaR_95": "95% VaR",
    "CVaR_95": "95% CVaR",
    "Sharpe Ratio": "夏普比率",
    "Sortino Ratio": "索提诺比率",
    "Calmar Ratio": "卡玛比率",
    "total_trades": "交易次数",
    "win_rate": "胜率",
    "profit_factor": "盈利因子",
    "average_win": "平均盈利",
    "average_loss": "平均亏损",
    "payoff_ratio": "盈亏比",
    "expectancy": "单笔期望收益",
    "average_holding_period": "平均持仓周期",
    "max_consecutive_wins": "最大连续盈利",
    "max_consecutive_losses": "最大连续亏损",
    "total_commission": "总手续费",
    "estimated_slippage_cost": "估算滑点成本",
    "turnover": "换手金额",
    "exposure_time": "持仓时间占比",
    "final_value": "最终权益",
    "initial_cash": "初始资金",
    "funding_cost": "资金费率支出",
    "funding_income": "资金费率收入",
    "net_funding": "净资金费率",
    "liquidation_count": "强平次数",
    "max_leverage_used": "最大使用杠杆",
    "total_return_bt": "最终收益率",
}

STRATEGY_NAME_ZH = {
    "sma_cross": "均线交叉",
    "rsi_mean_reversion": "RSI 均值回归",
    "breakout": "突破策略",
    "funding_filter": "资金费率过滤",
    "multi_factor": "多因子打分",
    "bollinger_mean_reversion": "布林带均值回归",
    "atr_trend_breakout": "ATR 趋势突破",
    "crypto_rotation": "多币种动量轮动",
}


def zh_metric_name(name: str) -> str:
    return METRIC_NAME_ZH.get(name, name)


def zh_strategy_name(name: str) -> str:
    return STRATEGY_NAME_ZH.get(name, name)


def format_metric_value(name: str, value: Any) -> str:
    try:
        v = float(value)
    except Exception:
        return "-" if value is None else str(value)
    pct_keys = ("return", "drawdown", "volatility", "VaR", "CVaR", "rate", "win_rate", "exposure_time", "CAGR")
    if name in {"total_return", "annual_return", "CAGR", "max_drawdown", "volatility", "downside_volatility", "VaR_95", "CVaR_95", "win_rate", "exposure_time", "total_return_bt"}:
        return f"{v:.2%}"
    if any(k in name for k in pct_keys) and abs(v) <= 3:
        return f"{v:.2%}"
    if abs(v) >= 1000:
        return f"{v:,.2f}"
    return f"{v:.4f}"


def localize_metrics(metrics: dict[str, Any]) -> dict[str, str]:
    return {zh_metric_name(k): format_metric_value(k, v) for k, v in metrics.items()}
