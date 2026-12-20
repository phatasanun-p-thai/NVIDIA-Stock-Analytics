"""Shared Streamlit theme, navigation and presentation helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional

import plotly.graph_objects as go
import streamlit as st

from utils import stock_data

NVIDIA_GREEN = "#76b900"
POSITIVE = "#22c55e"
NEGATIVE = "#ef4444"
NEUTRAL = "#9ca3af"
BACKGROUND = "#0b0f14"
PANEL = "#111820"
GRID = "#1f2933"
TEXT = "#e6edf3"
MUTED = "#8b98a5"

PAGES = [
    ("ภาพรวม", "app.py"),
    ("วิเคราะห์ราคาหุ้น", "pages/2_Stock_Analysis.py"),
    ("วิเคราะห์ทางเทคนิค", "pages/3_Technical_Analysis.py"),
    ("ข่าวโลก", "pages/4_Global_News.py"),
    ("วิเคราะห์ Sentiment", "pages/5_Sentiment_Analysis.py"),
    ("ทำนายด้วย Machine Learning", "pages/6_Prediction.py"),
]

_CSS = f"""
<style>
  [data-testid="stSidebarNav"] {{ display: none; }}
  .stApp {{ background: {BACKGROUND}; color: {TEXT}; }}
  .block-container {{ padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1500px; }}
  .sidebar-title {{ font-size: 1.15rem; font-weight: 700; color: {TEXT}; margin-bottom: 0.1rem; }}
  .sidebar-sub {{ font-size: 0.78rem; color: {MUTED}; margin-bottom: 1rem; }}
  .kpi-card {{
    background: linear-gradient(145deg, {PANEL}, #0e141b);
    border: 1px solid {GRID}; border-radius: 12px;
    padding: 14px 16px; margin-bottom: 10px; min-height: 96px;
    box-shadow: 0 6px 18px rgba(0,0,0,0.25);
  }}
  .kpi-label {{ font-size: 0.76rem; color: {MUTED}; letter-spacing: 0.02em; }}
  .kpi-value {{ font-size: 1.45rem; font-weight: 700; margin-top: 4px; }}
  .kpi-delta {{ font-size: 0.78rem; color: {MUTED}; margin-top: 3px; }}
  .section-title {{ font-size: 1.05rem; font-weight: 700; color: {TEXT}; margin: 0.8rem 0 0.5rem 0; }}
  .note-box {{
    background: rgba(118,185,0,0.07); border-left: 3px solid {NVIDIA_GREEN};
    padding: 10px 14px; border-radius: 6px; color: {TEXT}; font-size: 0.88rem;
    margin: 0.6rem 0 1rem 0;
  }}
  .news-card {{
    background: {PANEL}; border: 1px solid {GRID}; border-radius: 10px;
    padding: 12px 14px; margin-bottom: 10px;
  }}
  .news-meta {{ font-size: 0.76rem; color: {MUTED}; }}
  a {{ color: {NVIDIA_GREEN}; }}
  hr {{ border-color: {GRID}; }}
</style>
"""


def configure(title: str = "NVIDIA Stock Analytics Dashboard") -> None:
    """Must be the first Streamlit command in every entry script."""
    st.set_page_config(
        page_title=f"{title} | NVDA Analytics",
        page_icon=None,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(_CSS, unsafe_allow_html=True)


def _logo_path() -> Optional[Path]:
    path = Path(__file__).resolve().parent.parent / "assets" / "logo.png"
    return path if path.exists() else None


def render_sidebar(current_label: str) -> None:
    """Render branded sidebar with page navigation, period and refresh controls."""
    logo = _logo_path()
    if logo is not None:
        st.sidebar.image(str(logo), width=56)

    st.sidebar.markdown('<div class="sidebar-title">NVDA Analytics</div>', unsafe_allow_html=True)
    st.sidebar.markdown(
        '<div class="sidebar-sub">NASDAQ: NVDA · Yahoo Finance + GDELT</div>',
        unsafe_allow_html=True,
    )

    labels = [label for label, _ in PAGES]
    index = labels.index(current_label) if current_label in labels else 0
    choice = st.sidebar.radio("หน้า Dashboard", labels, index=index, key="nvda_nav")
    if choice != current_label:
        target = dict(PAGES)[choice]
        switch = getattr(st, "switch_page", None)
        if callable(switch):
            switch(target)
        else:
            st.session_state["nvda_nav_target"] = target
            st.rerun()

    st.sidebar.divider()
    st.sidebar.selectbox(
        "ช่วงเวลาข้อมูล",
        list(stock_data.PERIOD_OPTIONS.keys()),
        key="nvda_period",
        index=3,
        help="ใช้ร่วมกันทุกหน้า คำนวณ Indicator จากข้อมูลย้อนหลังก่อนตัดช่วงเวลา",
    )

    if button("Refresh ข้อมูล", sidebar=True):
        stock_data.clear_cache()
        st.rerun()

    st.sidebar.divider()
    try:
        snapshot = stock_data.get_history("1 เดือน")
        quality = stock_data.data_quality(snapshot)
        st.sidebar.caption(f"ข้อมูลล่าสุด: {quality['end']}")
        st.sidebar.caption(f"จำนวนแถว (1 เดือน): {quality['rows']:,}")
    except Exception as exc:
        st.sidebar.error(f"API ไม่พร้อมใช้งาน: {exc}")

    st.sidebar.caption(f"อัปเดตหน้า: {stock_data.now_string()}")


def get_period() -> str:
    """Return the globally selected period label."""
    return str(st.session_state.get("nvda_period", "1 ปี"))


def section_title(text: str) -> None:
    st.markdown(f'<div class="section-title">{text}</div>', unsafe_allow_html=True)


def note(text: str) -> None:
    st.markdown(f'<div class="note-box">{text}</div>', unsafe_allow_html=True)


def kpi_card(label: str, value: str, delta: str = "", color: str = TEXT) -> None:
    st.markdown(
        f"""
        <div class="kpi-card">
          <div class="kpi-label">{label}</div>
          <div class="kpi-value" style="color:{color};">{value}</div>
          <div class="kpi-delta">{delta}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def color_for_value(value: float) -> str:
    return POSITIVE if value > 0 else NEGATIVE if value < 0 else NEUTRAL


def _is_number(value) -> bool:
    try:
        import math

        return value is not None and math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def format_number(value, digits: int = 2) -> str:
    try:
        return f"{float(value):,.{digits}f}"
    except (TypeError, ValueError):
        return "—"


def format_pct(value, digits: int = 2) -> str:
    try:
        return f"{float(value):+.{digits}f}%"
    except (TypeError, ValueError):
        return "—"


def chart_config() -> Dict[str, object]:
    return {
        "displaylogo": False,
        "responsive": True,
        "scrollZoom": True,
        "displayModeBar": True,
        "toImageButtonOptions": {"format": "png", "scale": 2},
    }


def style_fig(fig: go.Figure, height: int = 430, hovermode: str = "x unified") -> go.Figure:
    """Apply the dark financial theme to a Plotly figure."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor=BACKGROUND,
        plot_bgcolor=PANEL,
        font={"color": TEXT, "family": "Arial, sans-serif", "size": 12},
        hovermode=hovermode,
        height=height,
        margin={"l": 12, "r": 12, "t": 40, "b": 12},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1},
        dragmode="pan",
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, showline=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, showline=False)
    return fig


def show_plot(fig: go.Figure, height: int = 430, hovermode: str = "x unified") -> None:
    try:
        st.plotly_chart(
            style_fig(fig, height=height, hovermode=hovermode),
            width="stretch",
            config=chart_config(),
        )
    except TypeError:  # Streamlit < 1.57
        st.plotly_chart(
            style_fig(fig, height=height, hovermode=hovermode),
            use_container_width=True,
            config=chart_config(),
        )


def button(label: str, *, sidebar: bool = False, width: str = "stretch"):
    """Render a button with width API compatible across Streamlit versions."""
    target = st.sidebar if sidebar else st
    try:
        return target.button(label, width=width)
    except TypeError:  # Streamlit < 1.57
        return target.button(label, use_container_width=(width == "stretch"))


def dataframe(frame, **kwargs) -> None:
    """Render a dataframe with width API compatible across Streamlit versions."""
    try:
        st.dataframe(frame, width="stretch", **kwargs)
    except TypeError:  # Streamlit < 1.57
        st.dataframe(frame, use_container_width=True, **kwargs)
