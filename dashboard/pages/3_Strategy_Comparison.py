from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.engine.cerebro_runner import BacktestRunner
from src.settings import load_config
from src.strategies import STRATEGY_REGISTRY
from src.utils.i18n import zh_metric_name, zh_strategy_name
from src.visualization.charts import create_comparison_figure
from src.visualization.dashboard_components import hero, load_dashboard_css


st.set_page_config(page_title="策略对比", layout="wide")
load_dashboard_css()
hero("策略对比", "在同一组加密货币数据上比较多策略或多币种组合表现。")
config = load_config()

with st.sidebar:
    selected = st.multiselect("策略", list(STRATEGY_REGISTRY), default=["sma_cross", "rsi_mean_reversion"], format_func=zh_strategy_name)
    symbol_text = st.text_input("标的，多个用英文逗号分隔", config["dashboard"]["default_symbol"])
    interval = st.text_input("周期", config["dashboard"]["default_interval"])
    start_date = st.text_input("开始日期", "2023-01-01")
    end_date = st.text_input("结束日期", "2023-03-01")
    run = st.button("运行对比", type="primary")

if run and selected:
    runner = BacktestRunner()
    symbols = [s.strip() for s in symbol_text.split(",") if s.strip()]
    results = {}
    rows = []
    with st.spinner("正在运行策略对比..."):
        for strategy in selected:
            try:
                result = runner.run(strategy_name=strategy, symbols=symbols, interval=interval, start_date=start_date, end_date=end_date, save=False)
                results[zh_strategy_name(strategy)] = pd.DataFrame(result["equity_curve"])
                row = {"strategy": zh_strategy_name(strategy)}
                row.update(result["metrics"])
                rows.append(row)
            except Exception as exc:
                st.warning(f"{zh_strategy_name(strategy)} 运行失败：{exc}")
    st.session_state["comparison_results"] = results
    st.session_state["comparison_metrics"] = pd.DataFrame(rows)

results = st.session_state.get("comparison_results")
metrics = st.session_state.get("comparison_metrics")
if not results:
    st.info("选择策略后点击“运行对比”。")
    st.stop()

st.plotly_chart(create_comparison_figure(results), width="stretch")
if metrics is not None and not metrics.empty:
    cols = [c for c in ["strategy", "total_return", "max_drawdown", "Sharpe Ratio", "win_rate", "profit_factor", "total_commission", "estimated_slippage_cost"] if c in metrics]
    st.dataframe(metrics[cols].rename(columns={c: zh_metric_name(c) for c in cols}).rename(columns={"strategy": "策略"}), width="stretch")
