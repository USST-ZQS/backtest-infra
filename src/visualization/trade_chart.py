from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def create_trade_pnl_distribution(trades: pd.DataFrame) -> go.Figure:
    if trades.empty or "pnlcomm" not in trades:
        return go.Figure().update_layout(template="plotly_white", height=320, title="交易盈亏分布")
    fig = px.histogram(trades, x="pnlcomm", nbins=40, title="交易盈亏分布")
    fig.update_layout(template="plotly_white", height=320, margin=dict(l=20, r=20, t=40, b=20))
    return fig


def create_win_loss_streak_chart(trades: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    if not trades.empty and "pnlcomm" in trades:
        df = trades.copy().reset_index(drop=True)
        df["win"] = df["pnlcomm"].astype(float) > 0
        streak = []
        current = 0
        last = None
        for value in df["win"]:
            current = current + 1 if value == last else 1
            streak.append(current if value else -current)
            last = value
        fig.add_trace(go.Bar(x=df.index + 1, y=streak, name="Streak"))
    fig.update_layout(template="plotly_white", height=300, title="连续盈亏分析", margin=dict(l=20, r=20, t=40, b=20))
    return fig


def create_holding_period_distribution(trades: pd.DataFrame) -> go.Figure:
    if trades.empty or "barlen" not in trades:
        return go.Figure().update_layout(template="plotly_white", height=300, title="持仓周期分布")
    fig = px.histogram(trades, x="barlen", nbins=30, title="持仓周期分布")
    fig.update_layout(template="plotly_white", height=300)
    return fig
