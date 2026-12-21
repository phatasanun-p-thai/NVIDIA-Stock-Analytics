"""Technical analysis page with separate indicator charts and explicit limitations."""

from __future__ import annotations

import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from utils import indicators, stock_data, ui


def _safe_series(data, column):
    return data[column] if column in data.columns else None


def render() -> None:
    ui.page_header(
        "INDICATORS",
        "Technical Analysis",
        "คำนวณ Indicator จากประวัติทั้งหมดก่อนตัดช่วงเวลา เพื่อป้องกันค่า NaN ช่วงเริ่มต้น",
        ticker="NASDAQ: NVDA",
    )

    period = ui.get_period()
    try:
        data = stock_data.get_indicator_data(period)
    except stock_data.DataFetchError as exc:
        st.error(f"ไม่สามารถดึงข้อมูลหุ้นได้: {exc}")
        return

    if data.empty:
        st.warning("ไม่มีข้อมูลในช่วงเวลาที่เลือก")
        return
    if data["SMA200"].notna().sum() == 0:
        st.warning("ช่วงเวลานี้สั้นเกินไปสำหรับ SMA200 แนะนำเลือก 1 ปีขึ้นไปใน Sidebar")

    ui.section_title("1) Moving Averages — SMA20 / SMA50 / SMA200 / EMA12 / EMA26")
    c1, c2, c3, c4, c5 = st.columns(5)
    options = [
        (c1, "SMA20", ui.SMA20_COLOR),
        (c2, "SMA50", ui.SMA50_COLOR),
        (c3, "SMA200", ui.SMA200_COLOR),
        (c4, "EMA12", "#34d399"),
        (c5, "EMA26", "#f472b6"),
    ]
    for container, column, _ in options:
        with container:
            st.checkbox(column, value=True, key=f"tech_{column}")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=data.index, y=data["Close"], name="Close", line={"color": ui.NVIDIA_GREEN, "width": 2}))
    for column, color in [(col, color) for _, col, color in options]:
        if st.session_state.get(f"tech_{column}", True) and _safe_series(data, column) is not None:
            fig.add_trace(go.Scatter(x=data.index, y=data[column], name=column, line={"color": color, "width": 1.5}))
    fig.update_layout(yaxis_title="ราคา (USD)")
    ui.set_date_range(fig, data.index)
    ui.show_plot(fig, height=420)
    with st.expander("ความหมายและวิธีอ่าน Moving Average"):
        st.write(
            "SMA คือค่าเฉลี่ยราคาปิดย้อนหลัง ส่วน EMA ให้น้ำหนักราคาล่าสุดมากกว่า "
            "เส้นระยะสั้นตอบสนองเร็วแต่สัญญาณปลอมสูง เส้นระยะยาวเช่น SMA200 มีความล่าช้า "
            "การที่ราคาอยู่เหนือค่าเฉลี่ยหรือเส้นสั้นตัดเส้นยาว เป็นเพียงการอ่านโครงสร้างแนวโน้ม "
            "ไม่ได้เป็นสัญญาณซื้อขายที่รับประกันผล"
        )
        st.caption("ข้อจำกัด: ลากตามราคา (lagging), ทำงานไม่ดีในตลาด sideways และไม่รวมปัจจัยข่าว")

    ui.section_title("2) Momentum — RSI14 และ MACD")
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08, row_heights=[0.45, 0.55])
    fig.add_trace(go.Scatter(x=data.index, y=data["RSI14"], name="RSI14", line={"color": ui.SMA200_COLOR}), row=1, col=1)
    fig.add_hline(y=70, line_dash="dash", line_color=ui.NEGATIVE, row=1, col=1)
    fig.add_hline(y=30, line_dash="dash", line_color=ui.POSITIVE, row=1, col=1)
    fig.add_trace(
        go.Bar(x=data.index, y=data["MACD_Hist"], name="MACD Hist", marker_color=_macd_colors(data), showlegend=False),
        row=2,
        col=1,
    )
    fig.add_trace(go.Scatter(x=data.index, y=data["MACD"], name="MACD", line={"color": ui.NVIDIA_GREEN}), row=2, col=1)
    fig.add_trace(go.Scatter(x=data.index, y=data["MACD_Signal"], name="Signal", line={"color": ui.SMA20_COLOR, "dash": "dot"}), row=2, col=1)
    fig.update_yaxes(title_text="RSI", range=[0, 100], row=1, col=1)
    fig.update_yaxes(title_text="MACD", row=2, col=1)
    ui.set_date_range(fig, data.index)
    ui.show_plot(fig, height=520)
    with st.expander("ความหมายและวิธีอ่าน RSI / MACD"):
        st.write(
            "RSI14 วัดความแรงของการเปลี่ยนแปลงราคาในช่วง 14 วัน ค่ามากกว่า 70 มักถูกเรียกว่า overbought "
            "และน้อยกว่า 30 มักถูกเรียกว่า oversold แต่ในแนวโน้มแรงค่า RSI สามารถอยู่ในโซนนั้นได้นาน "
            "MACD คือผลต่าง EMA12 − EMA26 เส้น Signal คือ EMA9 ของ MACD "
            "การตัดกันของ MACD กับ Signal สะท้อนการเปลี่ยนโมเมนตัม ไม่ใช่การรับประกันทิศทาง"
        )
        st.caption("ข้อจำกัด: RSI/MACD เป็น lagging indicator และให้สัญญาณปลอมได้มากในช่วงข่าวและความผันผวนสูง")

    ui.section_title("3) Daily Return และ Rolling Volatility (20 วัน, annualized)")
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08, row_heights=[0.5, 0.5])
    fig.add_trace(
        go.Bar(x=data.index, y=data["Daily Return"], name="Daily Return", marker_color=_hist_colors(data), showlegend=False),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(x=data.index, y=data["Rolling Volatility"], name="Volatility 20d", line={"color": "#a78bfa"}),
        row=2,
        col=1,
    )
    fig.add_hline(y=0, line_color=ui.MUTED, row=1, col=1)
    fig.update_yaxes(title_text="Return", row=1, col=1)
    fig.update_yaxes(title_text="Volatility (annualized)", row=2, col=1)
    ui.set_date_range(fig, data.index)
    ui.show_plot(fig, height=460)
    with st.expander("ความหมายและวิธีอ่าน Return / Volatility"):
        st.write(
            "Daily Return คือผลตอบแทนรายวัน Rolling Volatility คือส่วนเบี่ยงเบนมาตรฐานของผลตอบแทน 20 วัน "
            "คูณ sqrt(252) เพื่อแปลงเป็นขนาดรายปี ค่าที่เพิ่มขึ้นหมายถึงความผันผวนที่สูงขึ้น "
            "ไม่ได้บอกว่าราคาจะขึ้นหรือลง"
        )
        st.caption("ข้อจำกัด: ความผันผวนย้อนหลังไม่ได้ทำนายความผันผวนอนาคต และอาจกระโดดหลังเหตุการณ์ข่าวใหญ่")

    ui.note(indicators.INDICATOR_LIMITATIONS)

    with st.expander("ตาราง Indicator ล่าสุด"):
        columns = [
            "Close", "SMA20", "SMA50", "SMA200", "EMA12", "EMA26",
            "RSI14", "MACD", "MACD_Signal", "Daily Return", "Rolling Volatility",
        ]
        ui.dataframe(data[columns].tail(12).round(4))


def _hist_colors(data):
    import numpy as np

    values = data["Daily Return"].fillna(0.0).to_numpy(dtype=float)
    return np.where(values >= 0, ui.POSITIVE, ui.NEGATIVE)


def _macd_colors(data):
    import numpy as np

    values = np.nan_to_num(data["MACD_Hist"].to_numpy(dtype=float), nan=0.0)
    return np.where(values >= 0, ui.POSITIVE, ui.NEGATIVE)
