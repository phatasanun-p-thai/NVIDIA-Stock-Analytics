"""Overview page: latest quote, daily change, key levels and market trend."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from utils import stock_data, ui


def _volume_text(value: float) -> str:
    if value >= 1e9:
        return f"{value / 1e9:.2f}B shares"
    if value >= 1e6:
        return f"{value / 1e6:.1f}M shares"
    return f"{value:,.0f} shares"


def render() -> None:
    st.title("NVIDIA (NASDAQ: NVDA) — ภาพรวม")
    st.caption("ข้อมูลราคาจริงจาก Yahoo Finance · แนวโน้มคำนวณจากข้อมูลย้อนหลังเท่านั้น")

    period = ui.get_period()
    try:
        data = stock_data.get_indicator_data(period)
    except stock_data.DataFetchError as exc:
        st.error(f"ไม่สามารถดึงข้อมูลหุ้นได้: {exc}")
        st.info("กด Refresh ข้อมูลที่ Sidebar หรือตรวจสอบการเชื่อมต่ออินเทอร์เน็ต")
        return

    quote = stock_data.get_quote_summary(data)
    last = data.iloc[-1]
    rsi = last.get("RSI14")
    sma50 = last.get("SMA50")
    sma200 = last.get("SMA200")

    if ui._is_number(sma50) and ui._is_number(sma200):
        if quote["price"] > sma50 > sma200:
            trend = "ขาขึ้น (Price > SMA50 > SMA200)"
            trend_color = ui.POSITIVE
        elif quote["price"] < sma50 < sma200:
            trend = "ขาลง (Price < SMA50 < SMA200)"
            trend_color = ui.NEGATIVE
        else:
            trend = "ไม่ชัดเจน (SMA ยังไม่เรียงตัว)"
            trend_color = ui.NEUTRAL
    else:
        trend = "ไม่พอข้อมูล SMA50/SMA200"
        trend_color = ui.NEUTRAL

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        ui.kpi_card(
            "ราคาล่าสุด",
            f"${ui.format_number(quote['price'])}",
            f"เปลี่ยนแปลง {ui.format_number(quote['change'])} ({ui.format_pct(quote['change_pct'])})",
            ui.color_for_value(quote["change"]),
        )
        ui.kpi_card(
            "ราคาปิดล่าสุด (daily)",
            f"${ui.format_number(quote['last_close'])}",
            f"ข้อมูลถึง {data.index[-1].strftime('%Y-%m-%d')}",
        )
    with c2:
        ui.kpi_card(
            "เปลี่ยนแปลงรายวัน",
            ui.format_pct(quote["change_pct"]),
            "เทียบกับราคาปิดก่อนหน้า",
            ui.color_for_value(quote["change"]),
        )
        ui.kpi_card("ปริมาณการซื้อขาย", _volume_text(quote["volume"]), "แหล่งข้อมูล: Yahoo Finance")
    with c3:
        ui.kpi_card("ราคาสูงสุดในช่วงที่เลือก", f"${ui.format_number(data['High'].max())}", f"ช่วง {period}")
        ui.kpi_card("ราคาต่ำสุดในช่วงที่เลือก", f"${ui.format_number(data['Low'].min())}", f"ช่วง {period}")
    with c4:
        ui.kpi_card(
            "RSI14",
            ui.format_number(rsi) if ui._is_number(rsi) else "—",
            "อ่านค่า >70 / <30 ด้วยความระมัดระวัง",
            ui.NEUTRAL,
        )
        ui.kpi_card("Market Trend", trend, "เกณฑ์: ตำแหน่งราคาเทียบ SMA50 และ SMA200", trend_color)

    ui.section_title("กราฟราคาปิดและค่าเฉลี่ยเคลื่อนที่")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=data.index, y=data["Close"], name="Close", line={"color": ui.NVIDIA_GREEN, "width": 2}))
    for column, color in [("SMA20", "#60a5fa"), ("SMA50", "#f59e0b")]:
        if data[column].notna().any():
            fig.add_trace(go.Scatter(x=data.index, y=data[column], name=column, line={"color": color, "width": 1.4}))
    fig.update_layout(yaxis_title="ราคา (USD)", xaxis_title="วันที่")
    ui.show_plot(fig, height=390)

    ui.section_title("สรุปภาพรวมตลาด")
    high = data["High"].max()
    low = data["Low"].min()
    position = ((quote["price"] - low) / (high - low) * 100.0) if high > low else 0.0
    rsi_text = ui.format_number(rsi) if ui._is_number(rsi) else "ไม่พอข้อมูล"
    ui.note(
        f"ราคาล่าสุด ${ui.format_number(quote['price'])} อยู่ที่ {(ui.format_number(position, 1))}% ของช่วง "
        f"สูง-ต่ำใน {period} (${ui.format_number(low)}–${ui.format_number(high)}) "
        f"ผลตอบแทนรายวัน {ui.format_pct(quote['change_pct'])} และ RSI14 = {rsi_text} "
        f"แนวโน้มถูกจัดอยู่ในภาวะ **{trend}** ตามเกณฑ์ SMA50/SMA200 ที่ระบุไว้ "
        "การสรุปนี้เป็นการอ่านข้อมูลในอดีต ไม่ใช่คำแนะนำซื้อหรือขาย"
    )

    if quote.get("quote_error"):
        st.caption(f"หมายเหตุ quote live: ใช้ราคาปิดจากประวัติรายวันแทน ({quote['quote_error']})")

    with st.expander("ตรวจสอบคุณภาพข้อมูล"):
        quality = stock_data.data_quality(data)
        st.json(quality)
        ui.dataframe(data.tail(10))
