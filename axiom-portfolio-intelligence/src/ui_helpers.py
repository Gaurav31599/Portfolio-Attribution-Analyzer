from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


def apply_theme() -> None:
    st.markdown(
        """
        <style>
        .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stHeader"],
        .main {
            background: #f6f8fb;
            color: #102033;
        }
        .block-container {
            padding-top: 1.4rem;
            max-width: 1320px;
            color: #102033;
        }
        .block-container p,
        .block-container li,
        .block-container span,
        .block-container label,
        .block-container h1,
        .block-container h2,
        .block-container h3,
        .block-container h4,
        .block-container h5,
        .block-container h6,
        .block-container [data-testid="stMarkdownContainer"] {
            color: #102033;
        }
        [data-testid="stSidebar"],
        [data-testid="stSidebar"] > div {
            background: #071a2f;
            color: #f7fbff;
        }
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] .stMarkdown,
        [data-testid="stSidebar"] .stMarkdown *,
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] *,
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] span,
        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3 {
            color: #f7fbff !important;
        }
        [data-testid="stSidebar"] input,
        [data-testid="stSidebar"] textarea,
        [data-testid="stSidebar"] [data-baseweb="select"] *,
        [data-testid="stSidebar"] [data-baseweb="input"] *,
        [data-testid="stSidebar"] [data-baseweb="base-input"] * {
            color: #102033 !important;
        }
        [data-testid="stSidebar"] [data-baseweb="select"],
        [data-testid="stSidebar"] [data-baseweb="input"],
        [data-testid="stSidebar"] [data-baseweb="base-input"] {
            background: #ffffff !important;
        }
        [data-testid="stSidebar"] input::placeholder { color: #6b7a8c !important; }
        [data-testid="stSidebar"] [role="slider"],
        [data-testid="stSidebar"] [data-testid="stSlider"] *,
        [data-testid="stSidebar"] [data-testid="stFileUploader"] * {
            color: #f7fbff !important;
        }
        .stButton > button,
        .stDownloadButton > button,
        button[kind="primary"],
        button[kind="secondary"],
        button[kind="tertiary"] {
            background: #123c66 !important;
            border: 1px solid #2f6f9f !important;
            color: #ffffff !important;
            font-weight: 700 !important;
        }
        .stButton > button *,
        .stDownloadButton > button *,
        button[kind="primary"] *,
        button[kind="secondary"] *,
        button[kind="tertiary"] * {
            color: #ffffff !important;
        }
        .stButton > button:hover,
        .stDownloadButton > button:hover {
            background: #0b2a49 !important;
            border-color: #5f9fd0 !important;
            color: #ffffff !important;
        }
        .axiom-header {
            background: linear-gradient(135deg, #071a2f 0%, #123c66 100%);
            color: white; padding: 1.4rem 1.6rem; border-radius: 8px; margin-bottom: 1rem;
        }
        .axiom-header,
        .axiom-header * {
            color: #ffffff !important;
        }
        .axiom-subtitle { color: #c8d8ea; font-size: 1.05rem; }
        .kpi-card {
            background: white; border: 1px solid #dce5ef; border-radius: 8px;
            padding: 1rem; box-shadow: 0 1px 2px rgba(7,26,47,.06);
        }
        .kpi-label { color: #526579; font-size: .78rem; text-transform: uppercase; font-weight: 700; }
        .kpi-value { color: #071a2f; font-size: 1.55rem; font-weight: 800; margin-top: .25rem; }
        .positive { color: #047857; }
        .negative { color: #b91c1c; }
        .note-box {
            background: #eef5fb; border-left: 4px solid #2f6f9f; padding: .85rem 1rem;
            border-radius: 6px; color: #102033;
        }
        .footer { color: #5d6b7a; font-size: .82rem; text-align: center; margin-top: 2rem; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def fmt_pct(value: float, digits: int = 2) -> str:
    return "N/A" if pd.isna(value) else f"{value:.{digits}%}"


def fmt_currency(value: float) -> str:
    return "N/A" if pd.isna(value) else f"£{value:,.0f}"


def fmt_number(value: float, digits: int = 2) -> str:
    return "N/A" if pd.isna(value) else f"{value:.{digits}f}"


def kpi_card(label: str, value: str, positive: bool | None = None) -> None:
    cls = "positive" if positive is True else "negative" if positive is False else ""
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value {cls}">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def line_chart(series_map: dict[str, pd.Series], title: str, y_title: str) -> go.Figure:
    fig = go.Figure()
    for name, series in series_map.items():
        fig.add_trace(go.Scatter(x=series.index, y=series.values, mode="lines", name=name))
    fig.update_layout(title=title, template="plotly_white", yaxis_title=y_title, legend_title=None, height=390)
    return fig


def bar_chart(df: pd.DataFrame, x: str, y: str, title: str, color: str | None = None) -> go.Figure:
    fig = px.bar(df, x=x, y=y, color=color, title=title, template="plotly_white")
    fig.update_layout(height=390, legend_title=None)
    return fig


def drawdown_series(value_series: pd.Series) -> pd.Series:
    return value_series / value_series.cummax() - 1.0


def style_percent_table(df: pd.DataFrame, percent_cols: list[str], currency_cols: list[str] | None = None) -> pd.io.formats.style.Styler:
    formats = {col: "{:.2%}" for col in percent_cols if col in df.columns}
    formats.update({col: "£{:,.0f}" for col in (currency_cols or []) if col in df.columns})
    return df.style.format(formats)
