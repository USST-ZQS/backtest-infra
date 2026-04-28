from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from src.analyzers.drawdown import calculate_drawdown_curve


def create_drawdown_figure(equity_curve: pd.DataFrame) -> go.Figure:
    dd = calculate_drawdown_curve(equity_curve)
    fig = go.Figure()
    if not dd.empty:
        fig.add_trace(go.Scatter(x=dd["datetime"], y=dd["drawdown"], mode="lines", fill="tozeroy", name="回撤"))
    fig.update_layout(template="plotly_white", height=320, title="回撤曲线", margin=dict(l=20, r=20, t=48, b=20))
    fig.update_yaxes(title="回撤", tickformat=".0%")
    return fig


def create_underwater_figure(equity_curve: pd.DataFrame) -> go.Figure:
    fig = create_drawdown_figure(equity_curve)
    fig.update_layout(title="水下曲线")
    return fig
