from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.reports.run_registry import RunRegistry
from src.utils.i18n import format_metric_value, zh_metric_name, zh_strategy_name
from src.visualization.dashboard_components import hero, load_dashboard_css, metric_row


st.set_page_config(page_title="报告中心", layout="wide")
load_dashboard_css()
hero("报告中心", "从任务注册表读取历史回测，查看中文摘要并下载 HTML、CSV、Parquet 和 JSON。")

runs = RunRegistry().list_runs()
reports_root = ROOT / "reports_output"
if not runs:
    st.info("暂无任务注册记录。旧报告仍可在 reports_output 目录中手动查看。")
    st.stop()

selected = st.selectbox("回测任务", runs, format_func=lambda r: f"{r.get('created_at', '')} | {zh_strategy_name(r.get('strategy', ''))} | {r.get('run_id', '')}")
output_dir = Path(selected.get("output_dir") or reports_root / selected["run_id"])
metrics_path = output_dir / "metrics.json"
config_path = output_dir / "config.json"

st.subheader("任务摘要")
cols = st.columns(4)
cols[0].metric("策略", zh_strategy_name(selected.get("strategy", "")))
cols[1].metric("标的", ",".join(selected.get("symbols", [])) if isinstance(selected.get("symbols"), list) else selected.get("symbols", ""))
cols[2].metric("状态", selected.get("status", "-"))
cols[3].metric("周期", selected.get("interval", "-"))

if metrics_path.exists():
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    metric_row(metrics, ["total_return", "max_drawdown", "Sharpe Ratio", "win_rate", "final_value", "total_commission"])
    st.markdown(
        f"""
        <div class="cbt-note">
        本次回测累计收益为 {format_metric_value('total_return', metrics.get('total_return', 0.0))}，
        最大回撤为 {format_metric_value('max_drawdown', metrics.get('max_drawdown', 0.0))}，
        夏普比率为 {format_metric_value('Sharpe Ratio', metrics.get('Sharpe Ratio', 0.0))}。
        请结合样本外结果和交易次数判断策略稳定性。
        </div>
        """,
        unsafe_allow_html=True,
    )

st.subheader("下载")
download_cols = st.columns(4)
downloads = [("HTML 报告", "report.html"), ("交易明细 CSV", "trades.csv"), ("资金曲线 Parquet", "equity_curve.parquet"), ("配置 JSON", "config.json")]
for col, (label, filename) in zip(download_cols, downloads):
    path = output_dir / filename
    if path.exists():
        col.download_button(f"下载 {label}", data=path.read_bytes(), file_name=filename)
    else:
        col.caption(f"{label} 不存在")

tabs = st.tabs(["交易明细", "资金曲线", "配置", "任务原始记录"])
with tabs[0]:
    path = output_dir / "trades.csv"
    if path.exists():
        st.dataframe(pd.read_csv(path), width="stretch", height=320)
with tabs[1]:
    path = output_dir / "equity_curve.csv"
    if path.exists():
        st.dataframe(pd.read_csv(path), width="stretch", height=320)
with tabs[2]:
    if config_path.exists():
        st.json(json.loads(config_path.read_text(encoding="utf-8")))
with tabs[3]:
    st.json(selected)
