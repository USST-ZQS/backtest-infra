from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.datafeed.importer import infer_crypto_schema, normalize_uploaded_crypto_data, read_uploaded_file, save_standard_parquet
from src.datafeed.validators import build_data_quality_report
from src.visualization.dashboard_components import hero, info_card, load_dashboard_css


st.set_page_config(page_title="数据导入", layout="wide")
load_dashboard_css()
hero("数据导入", "上传 CSV、Excel 或 Parquet，自动识别字段并保存为标准分区数据集。")
info_card("导入只处理本地历史数据，不连接交易所 API，也不会读取或保存任何 API Key。")

uploaded = st.file_uploader("上传历史 K 线文件", type=["csv", "xlsx", "xls", "parquet"])
if not uploaded:
    st.stop()

try:
    raw = read_uploaded_file(uploaded)
except Exception as exc:
    st.error(f"读取文件失败：{exc}")
    st.stop()

mapping = infer_crypto_schema(raw)
st.subheader("字段自动映射")
st.json(mapping)

required = ["datetime", "open", "high", "low", "close", "volume"]
missing = [c for c in required if c not in mapping]
if missing:
    st.warning(f"以下必需字段未识别，请调整源文件字段名后重试：{missing}")
    st.dataframe(raw.head(50), width="stretch")
    st.stop()

with st.form("save_import"):
    c1, c2, c3, c4 = st.columns(4)
    exchange = c1.text_input("交易所", "binance")
    market = c2.selectbox("市场类型", ["spot", "futures_um", "futures_cm", "perp", "delivery"], index=1)
    symbol = c3.text_input("标的", "BTCUSDT")
    interval = c4.selectbox("周期", ["1m", "5m", "15m", "1h", "4h", "1d"], index=3)
    submitted = st.form_submit_button("标准化并保存", type="primary")

try:
    normalized = normalize_uploaded_crypto_data(raw, mapping)
    report = build_data_quality_report(normalized, interval if "interval" in locals() else "1h")
except Exception as exc:
    st.error(f"标准化失败：{exc}")
    st.stop()

cols = st.columns(4)
cols[0].metric("数据行数", f"{report['rows']:,}")
cols[1].metric("质量评分", f"{report['quality_score']:.1f}")
cols[2].metric("缺失 K 线", report["missing_bars_count"])
cols[3].metric("OHLC 异常", report["ohlc_error_count"])
st.dataframe(normalized.head(100), width="stretch", height=320)

if submitted:
    try:
        path = save_standard_parquet(normalized, exchange, market, symbol, interval)
        st.success(f"已保存到标准路径：{path}")
    except Exception as exc:
        st.error(f"保存失败：{exc}")
