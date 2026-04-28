from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.datafeed.parquet_loader import ParquetDataLoader
from src.datafeed.validators import build_data_quality_report
from src.settings import load_config
from src.visualization.charts import create_candlestick_figure, create_factor_scatter
from src.visualization.dashboard_components import hero, load_dashboard_css


st.set_page_config(page_title="数据中心", layout="wide")
load_dashboard_css()
hero("数据中心", "检查标准 Parquet 数据集的字段、连续性、异常值、K 线和衍生品辅助字段。")

config = load_config()
loader = ParquetDataLoader(config["data"]["root"])

with st.sidebar:
    st.markdown("### 数据选择")
    exchanges = loader.available_exchanges() or [config["data"]["exchange"]]
    exchange = st.selectbox("交易所", exchanges)
    markets = loader.available_markets(exchange) or [config["data"]["market"]]
    market = st.selectbox("市场类型", markets)
    symbols = loader.available_symbols(exchange, market) or [config["dashboard"]["default_symbol"]]
    symbol = st.selectbox("标的", symbols)
    intervals = loader.available_intervals(exchange, market, symbol) or [config["dashboard"]["default_interval"]]
    interval = st.selectbox("周期", intervals)
    start_date = st.text_input("开始日期", "")
    end_date = st.text_input("结束日期", "")

try:
    df = loader.load_symbol_data(exchange, market, symbol, interval, start_date or None, end_date or None)
except Exception as exc:
    st.error(f"加载数据失败：{exc}")
    st.stop()

report = build_data_quality_report(df, interval)
cols = st.columns(5)
cols[0].metric("数据行数", f"{report['rows']:,}")
cols[1].metric("质量评分", f"{report['quality_score']:.1f}")
cols[2].metric("缺失 K 线", report["missing_bars_count"])
cols[3].metric("重复时间戳", report["duplicate_datetimes"])
cols[4].metric("极端涨跌幅", report["extreme_return_count"])

st.plotly_chart(create_candlestick_figure(df, title=f"K 线图：{exchange}/{market} {symbol} {interval}"), width="stretch")

tabs = st.tabs(["质量报告", "字段列表", "衍生品字段", "因子关系", "原始数据"])
with tabs[0]:
    st.json(report)
    if report["missing_bars"]:
        st.write("缺失 K 线样例")
        st.dataframe(pd.DataFrame({"missing_datetime": report["missing_bars"]}), width="stretch")
with tabs[1]:
    st.dataframe(pd.DataFrame({"字段": df.columns, "类型": [str(df[c].dtype) for c in df.columns]}), width="stretch")
with tabs[2]:
    for col, title in [("funding_rate", "资金费率"), ("open_interest", "持仓量"), ("basis_rate", "基差率")]:
        if col in df:
            fig = px.line(df, x="datetime", y=col, title=title)
            fig.update_layout(template="plotly_white", height=260)
            st.plotly_chart(fig, width="stretch")
        else:
            st.info(f"当前数据缺少 {col} 字段，已自动降级。")
with tabs[3]:
    for factor in ["funding_rate", "open_interest", "basis_rate"]:
        if factor in df:
            st.plotly_chart(create_factor_scatter(df, factor), width="stretch")
with tabs[4]:
    st.dataframe(df.tail(config["dashboard"]["max_rows_display"]), width="stretch", height=420)
