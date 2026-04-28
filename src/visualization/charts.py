from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.utils.i18n import format_metric_value, zh_metric_name


def create_candlestick_figure(data: pd.DataFrame, trades: pd.DataFrame | None = None, title: str = "K 线买卖点复盘") -> go.Figure:
    df = data.copy()
    df["datetime"] = pd.to_datetime(df["datetime"], utc=True)
    rows = 2 if "volume" in df else 1
    fig = make_subplots(rows=rows, cols=1, shared_xaxes=True, vertical_spacing=0.03, row_heights=[0.72, 0.28] if rows == 2 else [1.0])
    fig.add_trace(
        go.Candlestick(x=df["datetime"], open=df["open"], high=df["high"], low=df["low"], close=df["close"], name="K线"),
        row=1,
        col=1,
    )
    if trades is not None and not trades.empty and "datetime" in trades:
        t = trades.copy()
        t["datetime"] = pd.to_datetime(t["datetime"], utc=True)
        side_col = "side" if "side" in t else None
        buys = t[t[side_col] == "buy"] if side_col else t[t.get("pnlcomm", 0) >= 0]
        sells = t[t[side_col] == "sell"] if side_col else t[t.get("pnlcomm", 0) < 0]
        y_col = "executed_price" if "executed_price" in t else "price"
        if not buys.empty:
            fig.add_trace(go.Scatter(x=buys["datetime"], y=buys[y_col], mode="markers", name="买入", marker=dict(symbol="triangle-up", size=11, color="#059669"), hovertemplate="买入<br>%{x}<br>价格=%{y}<extra></extra>"), row=1, col=1)
        if not sells.empty:
            fig.add_trace(go.Scatter(x=sells["datetime"], y=sells[y_col], mode="markers", name="卖出/平仓", marker=dict(symbol="triangle-down", size=11, color="#dc2626"), hovertemplate="卖出/平仓<br>%{x}<br>价格=%{y}<extra></extra>"), row=1, col=1)
    if rows == 2:
        fig.add_trace(go.Bar(x=df["datetime"], y=df["volume"], name="成交量"), row=2, col=1)
    fig.update_layout(template="plotly_white", height=620, title=title, margin=dict(l=20, r=20, t=44, b=20), xaxis_rangeslider_visible=False)
    return fig


def create_returns_histogram(equity_curve: pd.DataFrame) -> go.Figure:
    if equity_curve.empty:
        return go.Figure().update_layout(template="plotly_white", height=320)
    df = equity_curve.copy()
    df["datetime"] = pd.to_datetime(df["datetime"], utc=True)
    daily = df.sort_values("datetime").set_index("datetime")["equity"].resample("1D").last().pct_change().dropna()
    fig = px.histogram(daily, nbins=40, title="收益分布")
    fig.update_layout(template="plotly_white", height=320, showlegend=False)
    return fig


def create_rolling_sharpe(equity_curve: pd.DataFrame, window: int = 30) -> go.Figure:
    fig = go.Figure()
    if not equity_curve.empty:
        df = equity_curve.copy()
        df["datetime"] = pd.to_datetime(df["datetime"], utc=True)
        daily = df.sort_values("datetime").set_index("datetime")["equity"].resample("1D").last().pct_change().dropna()
        sharpe = daily.rolling(window).mean() / daily.rolling(window).std() * (365 ** 0.5)
        fig.add_trace(go.Scatter(x=sharpe.index, y=sharpe, mode="lines", name=f"{window}日夏普"))
    fig.update_layout(template="plotly_white", height=320, title="滚动夏普", margin=dict(l=20, r=20, t=40, b=20))
    return fig


def create_rolling_volatility(equity_curve: pd.DataFrame, window: int = 30) -> go.Figure:
    fig = go.Figure()
    if not equity_curve.empty:
        df = equity_curve.copy()
        df["datetime"] = pd.to_datetime(df["datetime"], utc=True)
        daily = df.sort_values("datetime").set_index("datetime")["equity"].resample("1D").last().pct_change().dropna()
        vol = daily.rolling(window).std() * (365 ** 0.5)
        fig.add_trace(go.Scatter(x=vol.index, y=vol, mode="lines", name=f"{window}日波动率"))
    fig.update_layout(template="plotly_white", height=320, title="滚动波动率", margin=dict(l=20, r=20, t=40, b=20))
    fig.update_yaxes(tickformat=".0%")
    return fig


def create_factor_scatter(data: pd.DataFrame, factor: str) -> go.Figure:
    if data.empty or factor not in data:
        return go.Figure().update_layout(template="plotly_white", height=320, title=f"{factor} 与收益关系")
    df = data.copy()
    df["next_return"] = df["close"].pct_change().shift(-1)
    fig = px.scatter(df, x=factor, y="next_return", title=f"{factor} 与下一根收益关系")
    clean = df[[factor, "next_return"]].dropna()
    if len(clean) > 2 and clean[factor].nunique() > 1:
        x = clean[factor].astype(float)
        y = clean["next_return"].astype(float)
        slope, intercept = pd.Series(y).cov(pd.Series(x)) / pd.Series(x).var(), y.mean() - (pd.Series(y).cov(pd.Series(x)) / pd.Series(x).var()) * x.mean()
        line_x = pd.Series([x.min(), x.max()])
        fig.add_trace(go.Scatter(x=line_x, y=intercept + slope * line_x, mode="lines", name="Linear fit"))
    fig.update_layout(template="plotly_white", height=340)
    return fig


def create_summary_table(metrics: dict) -> go.Figure:
    preferred = [
        "total_return",
        "CAGR",
        "max_drawdown",
        "Sharpe Ratio",
        "Sortino Ratio",
        "Calmar Ratio",
        "total_trades",
        "win_rate",
        "profit_factor",
        "expectancy",
    ]
    rows = [(k, metrics.get(k, 0.0)) for k in preferred if k in metrics]
    fig = go.Figure(
        data=[
            go.Table(
                header=dict(values=["指标", "数值"], fill_color="#f3f4f6", align="left"),
                cells=dict(values=[[zh_metric_name(r[0]) for r in rows], [format_metric_value(r[0], r[1]) for r in rows]], align="left"),
            )
        ]
    )
    fig.update_layout(template="plotly_white", height=min(420, 90 + 28 * len(rows)), margin=dict(l=10, r=10, t=20, b=10))
    return fig


def create_comparison_figure(results: dict[str, pd.DataFrame], y: str = "equity") -> go.Figure:
    fig = go.Figure()
    for name, df in results.items():
        if df.empty or y not in df:
            continue
        work = df.copy()
        work["datetime"] = pd.to_datetime(work["datetime"], utc=True)
        fig.add_trace(go.Scatter(x=work["datetime"], y=work[y], mode="lines", name=name))
    fig.update_layout(template="plotly_white", height=420, margin=dict(l=20, r=20, t=32, b=20), legend=dict(orientation="h"))
    return fig


def create_parameter_heatmap(results: pd.DataFrame, x: str, y: str, value: str) -> go.Figure:
    if results.empty or not {x, y, value}.issubset(results.columns):
        return go.Figure().update_layout(template="plotly_white", height=360, title=value)
    table = results.pivot_table(index=y, columns=x, values=value, aggfunc="mean")
    fig = px.imshow(table, aspect="auto", color_continuous_scale="RdYlGn", title=value)
    fig.update_layout(template="plotly_white", height=360, title=zh_metric_name(value))
    return fig


def _format_metric(value) -> str:
    try:
        v = float(value)
    except Exception:
        return str(value)
    if abs(v) <= 1 and any(name in str(value).lower() for name in ["return", "drawdown", "rate"]):
        return f"{v:.2%}"
    return f"{v:,.4f}"
