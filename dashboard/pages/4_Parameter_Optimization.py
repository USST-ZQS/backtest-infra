from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.engine.optimizer import GridSearchOptimizer
from src.engine.walk_forward import run_walk_forward
from src.settings import load_config
from src.strategies import STRATEGY_SCHEMAS
from src.utils.i18n import zh_metric_name, zh_strategy_name
from src.visualization.charts import create_parameter_heatmap
from src.visualization.dashboard_components import hero, load_dashboard_css


st.set_page_config(page_title="参数优化", layout="wide")
load_dashboard_css()
hero("参数优化", "支持普通网格搜索和 Walk-forward 样本外验证，帮助识别过拟合风险。")
config = load_config()


def parse_grid(text: str, cast=float):
    values = []
    for item in text.split(","):
        item = item.strip()
        if item:
            values.append(cast(item))
    return values


with st.sidebar:
    strategy = st.selectbox("策略", list(STRATEGY_SCHEMAS), format_func=zh_strategy_name)
    symbol = st.text_input("标的", config["dashboard"]["default_symbol"])
    interval = st.text_input("周期", config["dashboard"]["default_interval"])
    start_date = st.text_input("开始日期", "2023-01-01")
    end_date = st.text_input("结束日期", "2023-03-01")
    mode = st.radio("优化模式", ["普通网格搜索", "Walk-forward"])
    metric = st.selectbox("优化目标", ["夏普比率", "累计收益", "最大回撤", "Calmar", "综合评分"])
    schema = STRATEGY_SCHEMAS[strategy]
    st.markdown("### 参数网格")
    grid = {}
    for p in schema.params:
        if p.type == "int":
            default = f"{p.default},{min(int(p.default) * 2, int(p.max_value or p.default))}"
            values = parse_grid(st.text_input(p.label, default, key=f"grid_{strategy}_{p.name}"), int)
            if values:
                grid[p.name] = values
        elif p.type == "float" and p.name != "stake_pct":
            default = f"{p.default}"
            values = parse_grid(st.text_input(p.label, default, key=f"grid_{strategy}_{p.name}"), float)
            if values:
                grid[p.name] = values
    train_days = st.number_input("训练窗口天数", 7, 365, 30)
    test_days = st.number_input("测试窗口天数", 3, 180, 14)
    step_days = st.number_input("滚动步长", 1, 180, 14)
    run = st.button("开始优化", type="primary")

if run:
    try:
        with st.spinner("正在优化参数..."):
            if mode == "普通网格搜索":
                df = GridSearchOptimizer().run(strategy, grid, symbols=symbol, interval=interval, start_date=start_date, end_date=end_date)
                st.session_state["optimization_df"] = df
                st.session_state["walk_forward_df"] = None
            else:
                wf = run_walk_forward(strategy, grid, symbols=symbol, interval=interval, start_date=start_date, end_date=end_date, train_days=int(train_days), test_days=int(test_days), step_days=int(step_days), metric=metric)
                st.session_state["walk_forward_df"] = wf
                st.session_state["optimization_df"] = None
    except Exception as exc:
        st.error(f"优化失败：{exc}")

df = st.session_state.get("optimization_df")
wf = st.session_state.get("walk_forward_df")

if df is not None and not df.empty:
    st.subheader("网格搜索结果")
    st.dataframe(df, width="stretch", height=360)
    st.subheader("最优参数")
    st.json(df.iloc[0].to_dict())
    numeric_params = [k for k in grid if k in df.columns]
    if len(numeric_params) >= 2:
        c1, c2, c3 = st.columns(3)
        c1.plotly_chart(create_parameter_heatmap(df, numeric_params[0], numeric_params[1], "total_return"), width="stretch")
        c2.plotly_chart(create_parameter_heatmap(df, numeric_params[0], numeric_params[1], "Sharpe Ratio"), width="stretch")
        c3.plotly_chart(create_parameter_heatmap(df, numeric_params[0], numeric_params[1], "max_drawdown"), width="stretch")
elif wf is not None and not wf.empty:
    st.subheader("Walk-forward 样本外结果")
    st.dataframe(wf, width="stretch", height=360)
    if (wf["overfit_risk"] == "高").any():
        st.warning("部分窗口出现样本内好、样本外差的情况，过拟合风险较高。")
else:
    st.info("设置参数网格后点击“开始优化”。")
