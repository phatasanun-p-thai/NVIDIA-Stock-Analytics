"""NVDA Insight — Overview page: quote, KPIs, charts, trend and news preview."""

from __future__ import annotations

import html

import plotly.graph_objects as go
import streamlit as st

from utils import news_api, stock_data, ui


def _volume_text(value: float) -> str:
    if value >= 1e9:
        return f"{value / 1e9:.2f}B shares"
    if value >= 1e6:
        return f"{value / 1e6:.1f}M shares"
    return f"{value:,.0f} shares"


def _return_colors(data) -> list[str]:
    values = data["Daily Return"].fillna(0.0)
    return [ui.POSITIVE if v > 0 else ui.NEGATIVE if v < 0 else ui.NEUTRAL for v in values]


def _render_news_preview() -> None:
    ui.section_title("Latest News Preview")
    try:
        articles = news_api.fetch_news_for_topics(("NVIDIA",), "7d", "", 12)
    except Exception as exc:
        st.info(f"ยังไม่สามารถโหลดข่าวล่าสุดได้: {exc}")
        return

    if not articles:
        st.info("ไม่มีข่าว NVIDIA ในช่วง 7 วันล่าสุด ไม่มีการสร้างข่าวจำลอง")
        return

    for article in articles[:4]:
        title = html.escape(str(article.get("title") or "(ไม่มีหัวข้อข่าว)"), quote=True)
        url = html.escape(str(article.get("url") or ""), quote=True)
        title_html = f'<a href="{url}" target="_blank">{title}</a>' if url else title
        meta = " · ".join(
            [
                str(article.get("published") or article.get("seendate") or "ไม่ระบุเวลา"),
                str(article.get("source") or "ไม่ระบุสำนักข่าว"),
                str(article.get("country") or "ไม่ระบุประเทศ"),
            ]
        )
        st.markdown(
            f"""
            <div class="news-card">
              <div class="news-title">{title_html}</div>
              <div class="news-meta">{html.escape(meta, quote=True)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render() -> None:
    ui.page_header(
        "MARKET OVERVIEW",
        "NVIDIA Corporation",
        "ข้อมูลราคาจริงจาก Yahoo Finance · วิเคราะห์จากข้อมูลในอดีตเท่านั้น",
        ticker="NASDAQ: NVDA",
    )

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

    try:
        full = stock_data.load_full_history().tail(252)
        week_high = float(full["High"].max())
        week_low = float(full["Low"].min())
    except Exception:
        week_high, week_low = float(data["High"].max()), float(data["Low"].min())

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

    ui.section_title("Key Metrics")
    c1, c2, c3, c4, c5 = st.columns([1.2, 1.05, 1.05, 1.2, 0.9])
    with c1:
        ui.kpi_card(
            "Latest Price",
            f"${ui.format_number(quote['price'])}",
            f"Close (daily) ${ui.format_number(quote['last_close'])} · {data.index[-1].strftime('%Y-%m-%d')}",
            ui.color_for_value(quote["change"]),
            icon="$",
        )
    with c2:
        ui.kpi_card(
            "Daily Change",
            ui.format_pct(quote["change_pct"]),
            f"{ui.format_number(quote['change'])} USD vs previous close",
            ui.color_for_value(quote["change"]),
            icon="↗" if quote["change"] >= 0 else "↘",
        )
    with c3:
        ui.kpi_card(
            "Trading Volume",
            _volume_text(quote["volume"]),
            "Yahoo Finance · latest session",
            ui.TEXT,
            icon="▥",
        )
    with c4:
        ui.kpi_card(
            "52-Week High / Low",
            f"${ui.format_number(week_high)} / ${ui.format_number(week_low)}",
            "252 trading sessions · ไม่ใช่ช่วงที่เลือกใน Sidebar",
            ui.TEXT,
            icon="⌁",
        )
    with c5:
        ui.kpi_card(
            "RSI (14)",
            ui.format_number(rsi) if ui._is_number(rsi) else "—",
            ">70 overbought · <30 oversold",
            ui.NEUTRAL,
            icon="◐",
        )

    ui.section_title("Price Chart · Close + SMA20 / SMA50 / SMA200")
    chart_type = ui.chart_type_selector(
        ["Candlestick", "Line", "Bar", "Scatter"], "overview_chart_type", "Line"
    ) or "Line"
    fig = go.Figure()
    if chart_type == "Candlestick":
        fig.add_trace(
            go.Candlestick(
                x=data.index,
                open=data["Open"],
                high=data["High"],
                low=data["Low"],
                close=data["Close"],
                name="OHLC",
                increasing_line_color=ui.POSITIVE,
                decreasing_line_color=ui.NEGATIVE,
            )
        )
    elif chart_type == "Bar":
        colors = _return_colors(data)
        fig.add_trace(
            go.Bar(x=data.index, y=data["Close"], name="Close", marker_color=colors, opacity=0.9)
        )
    elif chart_type == "Scatter":
        fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data["Close"],
                mode="markers",
                name="Close",
                marker={"color": ui.NVIDIA_GREEN, "size": 6, "opacity": 0.8},
            )
        )
    else:
        fig.add_trace(
            go.Scatter(
                x=data.index,
                y=data["Close"],
                name="Close",
                line={"color": ui.NVIDIA_GREEN, "width": 2.2},
            )
        )
    if chart_type != "Scatter":
        for column, color in [
            ("SMA20", ui.SMA20_COLOR),
            ("SMA50", ui.SMA50_COLOR),
            ("SMA200", ui.SMA200_COLOR),
        ]:
            if data[column].notna().any():
                fig.add_trace(
                    go.Scatter(
                        x=data.index,
                        y=data[column],
                        name=column,
                        line={"color": color, "width": 1.5},
                        opacity=0.95,
                    )
                )
    fig.update_layout(yaxis_title="ราคา (USD)", xaxis_title="")
    ui.set_date_range(fig, data.index)
    ui.show_plot(fig, height=380)

    ui.section_title("Trading Volume")
    volume_fig = go.Figure()
    volume_fig.add_trace(
        go.Bar(
            x=data.index,
            y=data["Volume"],
            name="Volume",
            marker_color=_return_colors(data),
            opacity=0.82,
        )
    )
    volume_fig.update_layout(yaxis_title="Volume", xaxis_title="")
    ui.set_date_range(volume_fig, data.index)
    ui.show_plot(volume_fig, height=185)

    ui.section_title("Market Trend Indicator")
    trend_detail = (
        f"Price ${ui.format_number(quote['price'])} · SMA50 ${ui.format_number(sma50)} · "
        f"SMA200 ${ui.format_number(sma200)} · เกณฑ์: ตำแหน่งราคาเทียบ SMA50 และ SMA200"
    )
    ui.trend_card("MARKET TREND", trend, trend_detail, trend_color)

    high = data["High"].max()
    low = data["Low"].min()
    position = ((quote["price"] - low) / (high - low) * 100.0) if high > low else 0.0
    rsi_text = ui.format_number(rsi) if ui._is_number(rsi) else "ไม่พอข้อมูล"
    ui.note(
        f"ราคาล่าสุดอยู่ที่ {ui.format_number(position, 1)}% ของช่วงสูง-ต่ำใน {period} "
        f"(${ui.format_number(low)}–${ui.format_number(high)}) · ผลตอบแทนรายวัน {ui.format_pct(quote['change_pct'])} "
        f"· RSI14 {rsi_text} · แนวโน้ม **{trend}** ตามเกณฑ์ที่ระบุ "
        "การสรุปนี้เป็นการอ่านข้อมูลในอดีต ไม่ใช่คำแนะนำซื้อหรือขาย"
    )

    if quote.get("quote_error"):
        st.caption(f"หมายเหตุ quote live: ใช้ราคาปิดจากประวัติรายวันแทน ({quote['quote_error']})")

    _render_news_preview()

    with st.expander("ตรวจสอบคุณภาพข้อมูล"):
        quality = stock_data.data_quality(data)
        st.json(quality)
        ui.dataframe(data.tail(10))
