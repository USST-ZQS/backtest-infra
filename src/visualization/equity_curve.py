from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go


def create_equity_curve_figure(equity_curve: pd.DataFrame, benchmark: pd.DataFrame | None = None) -> go.Figure:
    fig = go.Figure()
    if not equity_curve.empty:
        df = equity_curve.copy()
        df["datetime"] = pd.to_datetime(df["datetime"], utc=True)
        fig.add_trace(go.Scatter(x=df["datetime"], y=df["equity"], mode="lines", name="策略资金曲线", line=dict(width=2)))
        if "cash" in df:
            fig.add_trace(go.Scatter(x=df["datetime"], y=df["cash"], mode="lines", name="现金", line=dict(width=1, dash="dot")))
    if benchmark is not None and not benchmark.empty:
        bench = benchmark.copy()
        bench["datetime"] = pd.to_datetime(bench["datetime"], utc=True)
        fig.add_trace(go.Scatter(x=bench["datetime"], y=bench["equity"], mode="lines", name="买入持有基准", line=dict(width=1.8, dash="dash")))
    fig.update_layout(template="plotly_white", height=420, title="资金曲线", margin=dict(l=20, r=20, t=48, b=20), legend=dict(orientation="h"))
    fig.update_yaxes(title="权益")
    return fig
