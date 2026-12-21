"""NVDA Insight — Stock Price Analysis with four interactive chart modes."""

from __future__ import annotations

from typing import Optional

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from utils import stock_data, ui

CHART_TYPES = ["Candlestick", "Line", "Bar", "Scatter"]
VALUE_COLUMNS = [
    "Close",
    "Open",
    "High",
    "Low",
    "Volume",
    "Daily Return",
    "SMA20",
    "SMA50",
    "SMA200",
]

MA_COLORS = {
    "SMA20": ui.SMA20_COLOR,
    "SMA50": ui.SMA50_COLOR,
    "SMA200": ui.SMA200_COLOR,
}


def _color_by_return(data) -> np.ndarray:
    values = data["Daily Return"].fillna(0.0).to_numpy(dtype=float)
    return np.where(values > 0, ui.POSITIVE, np.where(values < 0, ui.NEGATIVE, ui.NEUTRAL))


def _add_ma_lines(fig: go.Figure, data, row: int = 1) -> None:
    for column, color in MA_COLORS.items():
        if st.session_state.get(f"ma_{column}", False) and data[column].notna().any():
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data[column],
                    name=column,
                    line={"color": color, "width": 1.7},
                ),
                row=row,
                col=1,
            )


def _trendline(x, y) -> Optional[tuple]:
    mask = np.isfinite(np.asarray(x, dtype=float)) & np.isfinite(np.asarray(y, dtype=float))
    if mask.sum() < 3:
        return None
    try:
        slope, intercept = np.polyfit(np.asarray(x, dtype=float)[mask], np.asarray(y, dtype=float)[mask], 1)
        return slope, intercept
    except (np.linalg.LinAlgError, ValueError):
        return None


def render() -> None:
    ui.page_header(
        "PRICE ACTION",
        "Stock Price Analysis",
        "Candlestick · Line · Bar · Scatter · Zoom/Pan/Hover พร้อม SMA และ Volume",
        ticker="NASDAQ: NVDA",
    )

    period = ui.get_period()
    try:
        full = stock_data.get_indicator_data(period)
    except stock_data.DataFetchError as exc:
        st.error(f"ไม่สามารถดึงข้อมูลหุ้นได้: {exc}")
        return

    with st.expander("CHART CONTROLS", expanded=True):
        chart_type = (
            ui.chart_type_selector(CHART_TYPES, "nvda_chart_type", "Candlestick")
            or "Candlestick"
        )
        c1, c2, c3 = st.columns([1.1, 1.1, 1.5])
        with c1:
            y_var = st.selectbox("ตัวแปรที่แสดง", VALUE_COLUMNS, index=0)
            if chart_type == "Scatter":
                x_var = st.selectbox("แกน X", ["Date"] + VALUE_COLUMNS, index=5)
        with c2:
            st.caption("MOVING AVERAGES")
            st.checkbox("SMA20", key="ma_SMA20")
            st.checkbox("SMA50", key="ma_SMA50")
            st.checkbox("SMA200", key="ma_SMA200")
        with c3:
            st.caption("DISPLAY")
            show_volume = st.checkbox("แสดง Volume ใต้กราฟ", value=True)
            use_custom = st.checkbox("เลือกช่วงวันที่เอง (แทนช่วงเวลาใน Sidebar)")
            if use_custom:
                d1, d2 = st.columns(2)
                start = d1.date_input(
                    "วันที่เริ่มต้น",
                    value=full.index.min().date(),
                    min_value=full.index.min().date(),
                    max_value=full.index.max().date(),
                )
                end = d2.date_input(
                    "วันที่สิ้นสุด",
                    value=full.index.max().date(),
                    min_value=full.index.min().date(),
                    max_value=full.index.max().date(),
                )
                data = full.loc[
                    (full.index.date >= start) & (full.index.date <= end)
                ].copy()
            else:
                data = full.copy()

    if data.empty:
        st.warning("ไม่มีข้อมูลในช่วงวันที่ที่เลือก")
        return

    duplicate_volume = chart_type == "Bar" and y_var == "Volume"
    has_volume_subplot = show_volume and not duplicate_volume and chart_type != "Scatter"
    rows = 2 if has_volume_subplot else 1

    fig = make_subplots(
        rows=rows,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.06,
        row_heights=([0.76, 0.24] if rows == 2 else [1.0]),
    )

    if chart_type == "Candlestick":
        fig.add_trace(
            go.Candlestick(
                x=data.index,
                open=data["Open"],
                high=data["High"],
                low=data["Low"],
                close=data["Close"],
                name="OHLC",
                increasing_line_color=ui.NVIDIA_GREEN,
                decreasing_line_color=ui.NEGATIVE,
            ),
            row=1,
            col=1,
        )
        fig.update_layout(xaxis_rangeslider_visible=False)
        _add_ma_lines(fig, data)

    elif chart_type == "Line":
        fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data[y_var],
                name=y_var,
                line={"color": ui.NVIDIA_GREEN, "width": 2.2},
            ),
            row=1,
            col=1,
        )
        _add_ma_lines(fig, data)

    elif chart_type == "Bar":
        color = (
            _color_by_return(data)
            if y_var in ["Close", "Open", "High", "Low", "Daily Return"]
            else ui.NVIDIA_GREEN
        )
        fig.add_trace(
            go.Bar(x=data.index, y=data[y_var], name=y_var, marker_color=color, opacity=0.9),
            row=1,
            col=1,
        )

    else:
        x_values = data.index if x_var == "Date" else data[x_var]
        if x_var == "Date":
            x_numeric = np.arange(len(data), dtype=float)
            label = "วันที่"
        else:
            x_numeric = data[x_var].to_numpy(dtype=float)
            label = x_var
        y_values = data[y_var].to_numpy(dtype=float)
        fig.add_trace(
            go.Scatter(
                x=x_values,
                y=y_values,
                mode="markers",
                name=f"{y_var} vs {x_var}",
                marker={
                    "color": data["Daily Return"].fillna(0.0),
                    "colorscale": [[0, ui.NEGATIVE], [0.5, ui.NEUTRAL], [1, ui.POSITIVE]],
                    "cmin": -0.05,
                    "cmax": 0.05,
                    "showscale": True,
                    "colorbar": {"title": "Daily Return"},
                    "size": 7,
                    "opacity": 0.85,
                },
            ),
            row=1,
            col=1,
        )
        fit = _trendline(x_numeric, y_values)
        if fit is not None:
            slope, intercept = fit
            fig.add_trace(
                go.Scatter(
                    x=x_values,
                    y=slope * x_numeric + intercept,
                    mode="lines",
                    name="Linear fit",
                    line={"color": ui.NVIDIA_GREEN, "dash": "dash", "width": 1.5},
                ),
                row=1,
                col=1,
            )
        fig.update_xaxes(title_text=label, row=1, col=1)

    if has_volume_subplot:
        fig.add_trace(
            go.Bar(
                x=data.index,
                y=data["Volume"],
                name="Volume",
                marker_color=_color_by_return(data),
                showlegend=False,
                opacity=0.7,
            ),
            row=2,
            col=1,
        )
        fig.update_yaxes(title_text="Volume", row=2, col=1)

    y_title = (
        "ราคา (USD)"
        if y_var in ["Close", "Open", "High", "Low", "SMA20", "SMA50", "SMA200"]
        else y_var
    )
    if chart_type in ["Candlestick", "Line", "Bar"]:
        fig.update_yaxes(title_text=y_title, row=1, col=1)
    fig.update_xaxes(title_text="", row=rows, col=1)
    if chart_type != "Scatter" or x_var == "Date":
        ui.set_date_range(fig, data.index)

    ui.show_plot(fig, height=560 if rows == 2 else 460)
    st.caption("Zoom/Pan ด้วยเมนูกราฟ · Hover เพื่อดู Open / High / Low / Close / Volume")

    with st.expander("ตารางข้อมูลย้อนหลัง 15 แถว"):
        ui.dataframe(data.tail(15))
