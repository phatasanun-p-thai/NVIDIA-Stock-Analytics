"""Shared Streamlit theme, navigation and presentation helpers for NVDA Insight."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional

import plotly.graph_objects as go
import streamlit as st

from utils import stock_data

# Premium dark palette.
NVIDIA_GREEN = "#76B900"
SMA20_COLOR = "#F59E0B"
SMA50_COLOR = NVIDIA_GREEN
SMA200_COLOR = "#3B82F6"
POSITIVE = "#22C55E"
NEGATIVE = "#EF4444"
NEUTRAL = "#94A3B8"
BACKGROUND = "#0B0F14"
CARD = "#151C24"
PANEL = CARD
SECONDARY = "#202B36"
GRID = "#263544"
TEXT = "#F8FAFC"
MUTED = "#94A3B8"

PAGES = [
    ("ภาพรวม", "app.py"),
    ("วิเคราะห์ราคาหุ้น", "pages/2_Stock_Analysis.py"),
    ("วิเคราะห์ทางเทคนิค", "pages/3_Technical_Analysis.py"),
    ("ข่าวโลก", "pages/4_Global_News.py"),
    ("วิเคราะห์ Sentiment", "pages/5_Sentiment_Analysis.py"),
    ("ทำนายด้วย Machine Learning", "pages/6_Prediction.py"),
]

NAV_GROUPS = [
    (
        "MARKET ANALYSIS",
        [
            ("ภาพรวม", "app.py", "insights"),
            ("วิเคราะห์ราคาหุ้น", "pages/2_Stock_Analysis.py", "show_chart"),
            ("วิเคราะห์ทางเทคนิค", "pages/3_Technical_Analysis.py", "bar_chart"),
            ("ทำนายด้วย Machine Learning", "pages/6_Prediction.py", "science"),
        ],
    ),
    (
        "INTELLIGENCE",
        [
            ("ข่าวโลก", "pages/4_Global_News.py", "article"),
            ("วิเคราะห์ Sentiment", "pages/5_Sentiment_Analysis.py", "psychology"),
        ],
    ),
]

_FALLBACK_ICONS = {
    "ภาพรวม": "◈",
    "วิเคราะห์ราคาหุ้น": "▥",
    "วิเคราะห์ทางเทคนิค": "⌁",
    "ข่าวโลก": "▤",
    "วิเคราะห์ Sentiment": "◐",
    "ทำนายด้วย Machine Learning": "◇",
}


def configure(title: str = "NVDA Insight") -> None:
    """Must be the first Streamlit command in every entry script."""
    page_title = title if "NVDA Insight" in title else f"{title} | NVDA Insight"
    st.set_page_config(
        page_title=page_title,
        page_icon=None,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    css_path = Path(__file__).resolve().parent.parent / "assets" / "styles.css"
    if css_path.exists():
        st.markdown(css_path.read_text(encoding="utf-8"), unsafe_allow_html=True)


def _logo_path() -> Optional[Path]:
    path = Path(__file__).resolve().parent.parent / "assets" / "logo.png"
    return path if path.exists() else None


def _switch_to(target: str) -> None:
    switch = getattr(st, "switch_page", None)
    if callable(switch):
        switch(target)
    else:
        st.session_state["nvda_nav_target"] = target
        st.rerun()


def _render_radio_nav(current_label: str) -> None:
    """Render grouped icon navigation using radio widgets (works in every page)."""
    for group_title, items in NAV_GROUPS:
        key = "nvda_nav_" + group_title.lower().replace(" ", "_")
        options = [f"{_FALLBACK_ICONS[label]}  {label}" for label, _, _ in items]
        active = next(
            (option for option, (label, _, _) in zip(options, items) if label == current_label),
            None,
        )
        # Reset widget state on every page so inactive groups show no highlight.
        st.session_state[key] = active
        st.sidebar.markdown(
            f'<div class="nav-group">{group_title}</div>', unsafe_allow_html=True
        )
        try:
            choice = st.sidebar.radio(
                group_title,
                options,
                index=(options.index(active) if active else None),
                key=key,
                label_visibility="collapsed",
            )
        except TypeError:  # Streamlit versions without index=None
            choice = st.sidebar.radio(
                group_title,
                options,
                index=(options.index(active) if active else 0),
                key=key,
                label_visibility="collapsed",
            )
        if choice and choice != active:
            chosen_label = choice.split("  ", 1)[-1]
            target = next(path for label, path, _ in items if label == chosen_label)
            _switch_to(target)


def render_sidebar(current_label: str) -> None:
    """Render premium dark sidebar with grouped navigation and data controls."""
    logo = _logo_path()
    brand_icon = (
        f'<img src="data:image/png;base64,{__import__("base64").b64encode(logo.read_bytes()).decode()}" width="42" />'
        if logo is not None
        else ""
    )
    st.sidebar.markdown(
        f"""
        <div class="sidebar-brand">
          {brand_icon}
          <div>
            <div class="sidebar-brand-text">NVDA Insight</div>
            <div class="sidebar-brand-sub">Financial Intelligence</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.sidebar.markdown(
        '<div class="sidebar-status">NASDAQ: <strong>NVDA</strong> · Yahoo Finance + GDELT</div>',
        unsafe_allow_html=True,
    )

    _render_radio_nav(current_label)

    st.sidebar.markdown(
        '<div class="nav-group">DATA CONTROLS</div>', unsafe_allow_html=True
    )
    st.sidebar.selectbox(
        "ช่วงเวลาข้อมูล",
        list(stock_data.PERIOD_OPTIONS.keys()),
        key="nvda_period",
        index=3,
        help="ใช้ร่วมกันทุกหน้า คำนวณ Indicator จากข้อมูลย้อนหลังก่อนตัดช่วงเวลา",
    )
    if button("↻  Refresh ข้อมูล", sidebar=True):
        stock_data.clear_cache()
        st.rerun()

    try:
        snapshot = stock_data.get_history("1 เดือน")
        quality = stock_data.data_quality(snapshot)
        status = (
            f'<div class="sidebar-status">MARKET DATA · <strong>{quality["end"]}</strong>'
            f'<br>Rows (1M): {quality["rows"]:,}</div>'
        )
    except Exception as exc:
        status = f'<div class="sidebar-status">API unavailable<br>{str(exc)[:90]}</div>'
    st.sidebar.markdown(status, unsafe_allow_html=True)
    st.sidebar.caption(f"อัปเดตหน้า: {stock_data.now_string()}")


def get_period() -> str:
    """Return the globally selected period label."""
    return str(st.session_state.get("nvda_period", "1 ปี"))


def page_header(
    eyebrow: str, title: str, subtitle: str = "", ticker: str = ""
) -> None:
    """Render a consistent premium page header."""
    chip = f'<span class="ticker-chip">{ticker}</span>' if ticker else ""
    st.markdown(
        f"""
        <div class="page-eyebrow">{eyebrow}</div>
        <div class="page-title">{title}{chip}</div>
        <div class="page-subtitle">{subtitle}</div>
        """,
        unsafe_allow_html=True,
    )


def section_title(text: str) -> None:
    st.markdown(f'<div class="section-title">{text}</div>', unsafe_allow_html=True)


def note(text: str) -> None:
    st.markdown(f'<div class="note-box">{text}</div>', unsafe_allow_html=True)


def kpi_card(
    label: str,
    value: str,
    delta: str = "",
    color: str = TEXT,
    icon: str = "◆",
) -> None:
    st.markdown(
        f"""
        <div class="kpi-card">
          <div class="kpi-top">
            <span class="kpi-label">{label}</span>
            <span class="kpi-icon">{icon}</span>
          </div>
          <div class="kpi-value" style="color:{color};">{value}</div>
          <div class="kpi-delta">{delta}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def trend_card(label: str, value: str, detail: str, color: str = NEUTRAL) -> None:
    st.markdown(
        f"""
        <div class="trend-card" style="border-left-color:{color};">
          <div class="trend-label">{label}</div>
          <div class="trend-value" style="color:{color};">{value}</div>
          <div class="trend-detail">{detail}</div>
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
    """Apply the NVDA Insight dark chart theme."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor=BACKGROUND,
        plot_bgcolor=CARD,
        font={"color": TEXT, "family": "Inter, Segoe UI, Arial, sans-serif", "size": 12},
        hovermode=hovermode,
        hoverlabel={
            "bgcolor": SECONDARY,
            "bordercolor": GRID,
            "font": {"color": TEXT, "size": 12},
        },
        height=height,
        margin={"l": 14, "r": 14, "t": 42, "b": 14},
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "right",
            "x": 1,
            "font": {"color": MUTED},
        },
        dragmode="pan",
    )
    fig.update_xaxes(
        gridcolor=GRID,
        gridwidth=1,
        zeroline=False,
        showline=True,
        linecolor=GRID,
        tickfont={"color": MUTED},
        title_font={"color": MUTED},
    )
    fig.update_yaxes(
        gridcolor=GRID,
        gridwidth=1,
        zeroline=False,
        showline=True,
        linecolor=GRID,
        tickfont={"color": MUTED},
        title_font={"color": MUTED},
    )
    return fig


def set_date_range(fig: go.Figure, index, row: Optional[int] = None, col: int = 1) -> None:
    """Lock date axes to the actual data range (no future/empty date extension)."""
    if len(index) == 0:
        return
    start = index.min()
    end = index.max()
    if hasattr(start, "to_pydatetime"):
        start = start.to_pydatetime()
    if hasattr(end, "to_pydatetime"):
        end = end.to_pydatetime()
    kwargs = {"range": [start, end]}
    if row is None:
        fig.update_xaxes(**kwargs)
    else:
        fig.update_xaxes(**kwargs, row=row, col=col)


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


def chart_type_selector(options, key: str, default: str):
    """Premium segmented selector for chart modes with legacy fallback."""
    pills = getattr(st, "pills", None)
    if callable(pills):
        return pills(
            "รูปแบบกราฟ",
            options,
            selection_mode="single",
            default=default,
            key=key,
        )
    return st.radio(
        "รูปแบบกราฟ",
        options,
        index=list(options).index(default),
        horizontal=True,
        key=key,
    )


def dataframe(frame, **kwargs) -> None:
    """Render a dataframe with width API compatible across Streamlit versions."""
    try:
        st.dataframe(frame, width="stretch", **kwargs)
    except TypeError:  # Streamlit < 1.57
        st.dataframe(frame, use_container_width=True, **kwargs)
