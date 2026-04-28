from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.analyzers.monthly_returns import monthly_returns_table


def create_monthly_returns_heatmap(equity_curve: pd.DataFrame) -> go.Figure:
    table = monthly_returns_table(equity_curve)
    if table.empty:
        return go.Figure().update_layout(template="plotly_white", height=320, title="月度收益热力图")
    month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    table = table.reindex(columns=range(1, 13), fill_value=0.0)
    fig = px.imshow(
        table.values,
        x=month_labels,
        y=table.index.astype(str),
        color_continuous_scale="RdYlGn",
        zmin=-max(abs(table.values.min()), abs(table.values.max()), 0.01),
        zmax=max(abs(table.values.min()), abs(table.values.max()), 0.01),
        labels=dict(color="Return"),
        aspect="auto",
    )
    fig.update_layout(template="plotly_white", height=360, title="月度收益热力图", margin=dict(l=20, r=20, t=48, b=20))
    return fig
