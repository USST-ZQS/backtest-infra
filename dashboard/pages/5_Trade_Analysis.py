from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.visualization.dashboard_components import hero, load_dashboard_css
from src.visualization.trade_chart import create_holding_period_distribution, create_trade_pnl_distribution, create_win_loss_streak_chart


st.set_page_config(page_title="交易复盘", layout="wide")
load_dashboard_css()
hero("交易复盘", "查看交易明细、订单成本、盈亏分布、持仓周期和连续盈亏。")

result = st.session_state.get("last_result")
if not result:
    st.info("请先在“单策略回测”页面运行一次回测。")
    st.stop()

trades = pd.DataFrame(result.get("trades", []))
orders = pd.DataFrame(result.get("orders", []))
if trades.empty and orders.empty:
    st.warning("当前回测没有生成交易或订单记录。")
    st.stop()

with st.sidebar:
    base = trades if not trades.empty else orders
    symbols = ["全部"] + sorted(base["symbol"].dropna().unique().tolist()) if "symbol" in base else ["全部"]
    symbol = st.selectbox("标的", symbols)
    outcome = st.selectbox("交易结果", ["全部", "盈利", "亏损"])

filtered = trades.copy()
if not filtered.empty:
    if symbol != "全部":
        filtered = filtered[filtered["symbol"] == symbol]
    if outcome == "盈利":
        filtered = filtered[filtered["pnlcomm"] > 0]
    elif outcome == "亏损":
        filtered = filtered[filtered["pnlcomm"] < 0]

cols = st.columns(3)
cols[0].plotly_chart(create_trade_pnl_distribution(filtered), width="stretch")
cols[1].plotly_chart(create_holding_period_distribution(filtered), width="stretch")
cols[2].plotly_chart(create_win_loss_streak_chart(filtered), width="stretch")

tabs = st.tabs(["交易明细", "订单成本", "资金费率", "强平记录"])
with tabs[0]:
    st.dataframe(filtered, width="stretch", height=360)
with tabs[1]:
    st.dataframe(orders, width="stretch", height=360)
with tabs[2]:
    st.dataframe(pd.DataFrame(result.get("funding_records", [])), width="stretch", height=320)
with tabs[3]:
    st.dataframe(pd.DataFrame(result.get("liquidation_records", [])), width="stretch", height=320)
