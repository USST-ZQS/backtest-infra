from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.reports.run_registry import RunRegistry
from src.settings import load_config
from src.utils.i18n import format_metric_value, zh_metric_name, zh_strategy_name
from src.visualization.dashboard_components import hero, info_card, load_dashboard_css


st.set_page_config(page_title="本地加密货币量化研究工作台", layout="wide")
load_dashboard_css()

config = load_config()
hero("本地加密货币量化研究工作台", "面向 crypto spot、USDT 永续、币本位永续与交割合约的本地回测、研究和报告系统。")

cols = st.columns(4)
cols[0].metric("默认交易所", config["data"]["exchange"])
cols[1].metric("默认市场", config["data"]["market"])
cols[2].metric("默认周期", config["dashboard"]["default_interval"])
cols[3].metric("初始资金", f"{config['backtest']['initial_cash']:,.0f}")

info_card("本系统仅用于本地研究和回测，不连接交易所实盘 API，不保存 API Key，不进行真实下单，不构成投资建议。")

left, right = st.columns([1.2, 1])
with left:
    st.subheader("当前系统能力")
    st.markdown(
        """
- 标准 Parquet 分区数据读取、上传、字段映射和质量检测
- Backtrader 事件驱动回测、手续费、滑点、资金费率和杠杆近似模拟
- 单策略回测、策略对比、参数优化、Walk-forward 样本外验证
- 资金曲线、回撤曲线、月度收益、K 线买卖点和交易复盘
- HTML、CSV、Parquet、JSON 报告导出
"""
    )

with right:
    st.subheader("快速入口")
    st.markdown(
        """
1. 到 **数据导入** 上传 CSV/Parquet 并保存为标准数据集。
2. 到 **数据中心** 检查质量评分、缺失 K 线和异常值。
3. 到 **单策略回测** 选择策略、参数、手续费、滑点和杠杆。
4. 到 **报告中心** 查看历史任务和下载报告。
"""
    )

st.subheader("最近 5 次回测")
runs = RunRegistry().list_runs(limit=5)
if runs:
    df = pd.DataFrame(runs)
    show_cols = [c for c in ["created_at", "run_id", "strategy", "symbols", "status", "final_value", "total_return", "max_drawdown", "Sharpe Ratio"] if c in df]
    view = df[show_cols].copy()
    if "strategy" in view:
        view["strategy"] = view["strategy"].map(zh_strategy_name)
    rename = {c: zh_metric_name(c) for c in view.columns}
    rename.update({"created_at": "创建时间", "run_id": "任务 ID", "strategy": "策略", "symbols": "标的", "status": "状态"})
    st.dataframe(view.rename(columns=rename), width="stretch", height=260)
else:
    st.info("暂无历史回测。可以先运行 `python3 scripts/generate_sample_data.py`，再到“单策略回测”页面启动一次回测。")
