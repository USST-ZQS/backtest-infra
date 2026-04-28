from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.utils.i18n import format_metric_value, zh_metric_name, zh_strategy_name
from src.visualization.charts import create_summary_table
from src.visualization.drawdown_chart import create_drawdown_figure
from src.visualization.equity_curve import create_equity_curve_figure


def build_report_html(metrics: dict, equity_curve: pd.DataFrame, trades: pd.DataFrame, result: dict | None = None) -> str:
    result = result or {}
    equity_fig = create_equity_curve_figure(equity_curve)
    dd_fig = create_drawdown_figure(equity_curve)
    summary_fig = create_summary_table(metrics)
    trades_html = trades.tail(200).to_html(index=False, classes="table") if not trades.empty else "<p>No closed trades.</p>"
    config = result.get("config", {})
    funding = pd.DataFrame(result.get("funding_records", []))
    liquidation = pd.DataFrame(result.get("liquidation_records", []))
    risk_rejections = pd.DataFrame(result.get("risk_rejections", []))
    funding_html = funding.tail(100).to_html(index=False, classes="table") if not funding.empty else "<p>无资金费率记录。</p>"
    liquidation_html = liquidation.tail(100).to_html(index=False, classes="table") if not liquidation.empty else "<p>无强平记录。</p>"
    rejection_html = risk_rejections.tail(100).to_html(index=False, classes="table") if not risk_rejections.empty else "<p>无风控拒单记录。</p>"
    summary = _build_zh_summary(metrics)
    config_html = pd.DataFrame([config]).to_html(index=False, classes="table") if config else "<p>无配置摘要。</p>"
    return f"""
<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>加密货币回测报告</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif; margin: 32px; color: #1f2937; }}
    h1, h2 {{ margin-bottom: 8px; }}
    .table {{ border-collapse: collapse; width: 100%; font-size: 13px; }}
    .table th, .table td {{ border-bottom: 1px solid #e5e7eb; padding: 6px 8px; text-align: right; }}
  </style>
</head>
<body>
  <h1>加密货币回测报告</h1>
  <p>{summary}</p>
  <h2>回测配置摘要</h2>
  {config_html}
  <h2>核心指标</h2>
  {summary_fig.to_html(full_html=False, include_plotlyjs="cdn")}
  <h2>资金曲线</h2>
  {equity_fig.to_html(full_html=False, include_plotlyjs=False)}
  <h2>回撤曲线</h2>
  {dd_fig.to_html(full_html=False, include_plotlyjs=False)}
  <h2>交易分析表</h2>
  {trades_html}
  <h2>风控拒单记录</h2>
  {rejection_html}
  <h2>资金费率记录</h2>
  {funding_html}
  <h2>强平记录</h2>
  {liquidation_html}
  <h2>风险提示</h2>
  <p>本报告仅用于本地研究和回测。交易成本、滑点、资金费率和强平均为研究型近似模拟，不代表真实交易所账户结果，不构成投资建议。</p>
</body>
</html>
"""


def export_html_report(html: str, path: str | Path) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(html, encoding="utf-8")
    return p


def _build_zh_summary(metrics: dict) -> str:
    return (
        f"本次回测期间，策略累计收益为 {format_metric_value('total_return', metrics.get('total_return', 0.0))}，"
        f"最大回撤为 {format_metric_value('max_drawdown', metrics.get('max_drawdown', 0.0))}，"
        f"夏普比率为 {format_metric_value('Sharpe Ratio', metrics.get('Sharpe Ratio', 0.0))}，"
        f"共交易 {format_metric_value('total_trades', metrics.get('total_trades', 0.0))} 次，"
        f"胜率为 {format_metric_value('win_rate', metrics.get('win_rate', 0.0))}。"
        "若样本外表现明显弱于样本内，请谨慎评估过拟合风险。"
    )
