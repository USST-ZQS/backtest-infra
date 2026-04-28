from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.engine.cerebro_runner import BacktestRunner
from src.settings import load_config
from src.strategies import STRATEGY_REGISTRY, STRATEGY_SCHEMAS
from src.utils.i18n import zh_strategy_name
from src.visualization.charts import create_candlestick_figure, create_returns_histogram, create_rolling_sharpe, create_rolling_volatility, create_summary_table
from src.visualization.dashboard_components import hero, load_dashboard_css, metric_row
from src.visualization.drawdown_chart import create_drawdown_figure
from src.visualization.equity_curve import create_equity_curve_figure
from src.visualization.monthly_heatmap import create_monthly_returns_heatmap
from src.visualization.trade_chart import create_holding_period_distribution, create_trade_pnl_distribution


st.set_page_config(page_title="单策略回测", layout="wide")
load_dashboard_css()
hero("单策略回测", "选择策略、标的、时间范围、交易成本、杠杆和风控参数，运行本地 Backtrader 回测。")

config = load_config()


def render_param_inputs(strategy_name: str) -> dict:
    schema = STRATEGY_SCHEMAS[strategy_name]
    st.markdown(f"**策略说明：** {schema.description}")
    params = {}
    for p in schema.params:
        key = f"param_{strategy_name}_{p.name}"
        if p.type == "int":
            params[p.name] = st.number_input(p.label, min_value=int(p.min_value or 0), max_value=int(p.max_value or 100000), value=int(p.default), step=int(p.step or 1), key=key, help=p.help)
        elif p.type == "float":
            params[p.name] = st.number_input(p.label, min_value=float(p.min_value if p.min_value is not None else -1e9), max_value=float(p.max_value if p.max_value is not None else 1e9), value=float(p.default), step=float(p.step or 0.01), key=key, help=p.help, format="%.6f")
        elif p.type == "bool":
            params[p.name] = st.checkbox(p.label, value=bool(p.default), key=key, help=p.help)
        elif p.type == "select":
            options = p.options or [p.default]
            params[p.name] = st.selectbox(p.label, options, index=options.index(p.default) if p.default in options else 0, key=key, help=p.help)
    return params


with st.sidebar:
    st.markdown("### 回测设置")
    strategy = st.selectbox("策略", list(STRATEGY_REGISTRY), format_func=zh_strategy_name)
    symbol_text = st.text_input("标的，多个用英文逗号分隔", config["dashboard"]["default_symbol"])
    exchange = st.text_input("交易所", config["data"]["exchange"])
    market = st.selectbox("市场类型", ["spot", "futures_um", "futures_cm", "perp", "delivery"], index=1)
    interval = st.text_input("周期", config["dashboard"]["default_interval"])
    start_date = st.text_input("开始日期", "2023-01-01")
    end_date = st.text_input("结束日期", "2023-03-01")
    initial_cash = st.number_input("初始资金", min_value=1000.0, value=float(config["backtest"]["initial_cash"]), step=1000.0)
    commission = st.number_input("Taker 手续费", min_value=0.0, value=float(config["backtest"]["commission"]), step=0.0001, format="%.5f")
    slippage = st.number_input("基础滑点", min_value=0.0, value=float(config["backtest"]["slippage"]), step=0.0001, format="%.5f")
    slippage_mode = st.selectbox("滑点模式", ["fixed_pct", "volatility", "volume_impact", "composite"], index=0)
    leverage = st.number_input("杠杆倍数", min_value=1.0, max_value=125.0, value=float(config["backtest"].get("leverage", 1.0)), step=1.0)
    liquidation_enabled = st.checkbox("启用强平近似模拟", value=False)
    st.markdown("### 风控")
    stop_loss_pct = st.number_input("单笔止损", 0.0, 1.0, 0.0, 0.01, format="%.4f")
    take_profit_pct = st.number_input("单笔止盈", 0.0, 5.0, 0.0, 0.01, format="%.4f")
    trailing_stop_pct = st.number_input("移动止损", 0.0, 1.0, 0.0, 0.01, format="%.4f")
    st.markdown("### 策略参数")
    strategy_params = render_param_inputs(strategy)
    run = st.button("运行回测", type="primary")

if run:
    symbols = [s.strip() for s in symbol_text.split(",") if s.strip()]
    risk_params = {"stop_loss_pct": stop_loss_pct, "take_profit_pct": take_profit_pct, "trailing_stop_pct": trailing_stop_pct, "max_leverage": leverage}
    try:
        with st.spinner("正在运行 Backtrader 回测..."):
            result = BacktestRunner().run(
                strategy_name=strategy,
                symbols=symbols,
                exchange=exchange,
                market=market,
                interval=interval,
                start_date=start_date or None,
                end_date=end_date or None,
                initial_cash=initial_cash,
                commission=commission,
                slippage=slippage,
                slippage_mode=slippage_mode,
                leverage=leverage,
                liquidation_enabled=liquidation_enabled,
                strategy_params=strategy_params,
                risk_params=risk_params,
                save=True,
            )
        st.session_state["last_result"] = result
        st.success("回测完成，报告已保存。")
    except Exception as exc:
        st.error(f"回测失败：{exc}")

result = st.session_state.get("last_result")
if not result:
    st.info("请在左侧设置参数后点击“运行回测”。")
    st.stop()

metrics = result["metrics"]
metric_row(metrics, ["total_return", "max_drawdown", "Sharpe Ratio", "win_rate", "total_commission", "estimated_slippage_cost", "net_funding", "liquidation_count"])

equity = pd.DataFrame(result["equity_curve"])
benchmark = pd.DataFrame(result["benchmark"])
trades = pd.DataFrame(result["trades"])
orders = pd.DataFrame(result["orders"])
raw_data = result.get("raw_data", {})
first_data = next(iter(raw_data.values())) if raw_data else pd.DataFrame()

tabs = st.tabs(["资金与回撤", "K 线复盘", "收益与风险", "交易分析", "资金费率/OI/基差", "导出"])
with tabs[0]:
    st.plotly_chart(create_equity_curve_figure(equity, benchmark), width="stretch")
    st.plotly_chart(create_drawdown_figure(equity), width="stretch")
with tabs[1]:
    if not first_data.empty:
        st.plotly_chart(create_candlestick_figure(first_data, orders, title="K 线买卖点复盘"), width="stretch")
with tabs[2]:
    c1, c2 = st.columns(2)
    c1.plotly_chart(create_returns_histogram(equity), width="stretch")
    c2.plotly_chart(create_monthly_returns_heatmap(equity), width="stretch")
    c3, c4 = st.columns(2)
    c3.plotly_chart(create_rolling_sharpe(equity), width="stretch")
    c4.plotly_chart(create_rolling_volatility(equity), width="stretch")
    st.plotly_chart(create_summary_table(metrics), width="stretch")
with tabs[3]:
    c1, c2 = st.columns(2)
    c1.plotly_chart(create_trade_pnl_distribution(trades), width="stretch")
    c2.plotly_chart(create_holding_period_distribution(trades), width="stretch")
    st.dataframe(trades, width="stretch", height=320)
with tabs[4]:
    if first_data.empty:
        st.info("无可展示数据。")
    for col, title in [("funding_rate", "资金费率"), ("open_interest", "持仓量"), ("basis_rate", "基差率")]:
        if col in first_data:
            fig = px.line(first_data, x="datetime", y=col, title=title)
            fig.update_layout(template="plotly_white", height=260)
            st.plotly_chart(fig, width="stretch")
with tabs[5]:
    artifacts = result.get("artifacts", {})
    st.json(artifacts)
    for label, key in [("下载 HTML 报告", "html"), ("下载交易明细 CSV", "trades_csv"), ("下载资金曲线 Parquet", "equity_parquet"), ("下载配置 JSON", "config_json")]:
        path = artifacts.get(key)
        if path and Path(path).exists():
            st.download_button(label, data=Path(path).read_bytes(), file_name=Path(path).name)
