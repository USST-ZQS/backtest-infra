from __future__ import annotations

import pandas as pd
import streamlit as st

from src.settings import get_project_root
from src.utils.i18n import format_metric_value, zh_metric_name


def load_dashboard_css() -> None:
    css_path = get_project_root() / "dashboard" / "assets" / "style.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def hero(title: str, subtitle: str) -> None:
    st.markdown(f'<div class="cbt-hero"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)


def info_card(text: str) -> None:
    st.markdown(f'<div class="cbt-note">{text}</div>', unsafe_allow_html=True)


def metric_row(metrics: dict, keys: list[str]) -> None:
    cols = st.columns(len(keys))
    for col, key in zip(cols, keys):
        value = metrics.get(key, 0.0)
        col.markdown(
            f"""
            <div class="cbt-metric-card">
              <div class="cbt-metric-label">{zh_metric_name(key)}</div>
              <div class="cbt-metric-value">{format_metric_value(key, value)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def dataframe_preview(df: pd.DataFrame, max_rows: int = 5000) -> None:
    st.dataframe(df.tail(max_rows), width="stretch", height=360)
