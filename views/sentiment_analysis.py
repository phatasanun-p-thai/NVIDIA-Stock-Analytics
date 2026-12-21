"""Sentiment Analysis page: VADER scores on English GDELT headlines."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils import sentiment, ui
from views import news_common

COLORS = {"Positive": ui.POSITIVE, "Neutral": ui.NEUTRAL, "Negative": ui.NEGATIVE}


def _as_datetime(value):
    try:
        parsed = pd.to_datetime(value, errors="coerce")
    except (ValueError, TypeError):
        return None
    return parsed.to_pydatetime() if not pd.isna(parsed) else None


def render() -> None:
    ui.page_header(
        "INTELLIGENCE",
        "Sentiment Analysis",
        "คะแนนจาก headline ภาษาอังกฤษด้วย VADER · ไม่นำข่าวที่ไม่ได้คะแนนมารวมสัดส่วน",
        ticker="VADER · EN",
    )

    topics, timespan, keyword, limit = news_common.news_controls()
    articles = news_common.load_news(topics, timespan, keyword, limit)
    if not articles:
        st.warning("ไม่มีข้อมูลข่าว จึงไม่แสดง Sentiment ไม่มีการสร้างข้อมูลปลอม")
        return

    try:
        scored, skipped = sentiment.annotate_articles(articles)
    except sentiment.SentimentDependencyError as exc:
        st.error(str(exc))
        return

    if not scored:
        st.warning("ข่าวทุกชิ้นไม่สามารถให้คะแนนได้ จึงไม่มีสัดส่วน Sentiment ที่เชื่อถือได้")
        return

    summary = sentiment.summarize(scored)
    counts = summary["counts"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("ข่าวที่ให้คะแนน", f"{summary['total']:,}")
    c2.metric("ข่าวที่ไม่ได้คะแนน (ตัดออก)", f"{skipped:,}")
    c3.metric("คะแนนเฉลี่ย", f"{summary['average']:+.3f}")
    c4.metric(" Sentiment เด่น", str(summary["dominant"]))

    ui.section_title("สัดส่วน Sentiment")
    left, right = st.columns([1, 1.25])
    with left:
        pie = go.Figure(
            go.Pie(
                labels=list(counts.keys()),
                values=list(counts.values()),
                marker={"colors": [COLORS[key] for key in counts]},
                hole=0.45,
                textinfo="label+percent+value",
            )
        )
        ui.show_plot(pie, height=360, hovermode="closest")
    with right:
        bar = go.Figure(
            go.Bar(
                x=list(counts.keys()),
                y=list(counts.values()),
                marker={"color": [COLORS[key] for key in counts]},
                text=list(counts.values()),
                textposition="outside",
            )
        )
        bar.update_layout(yaxis_title="จำนวนข่าว", xaxis_title="Sentiment")
        ui.show_plot(bar, height=360, hovermode="closest")

    ui.section_title("Timeline: คะแนน Sentiment ตามเวลา")
    timeline = st.session_state.get("gdelt_timespan", "7 วันล่าสุด")
    scoped = [article for article in scored if article.get("published") or article.get("seendate")]
    if scoped:
        fig = go.Figure()
        for label in ["Positive", "Neutral", "Negative"]:
            items = [a for a in scoped if a.get("sentiment") == label]
            if not items:
                continue
            fig.add_trace(
                go.Scatter(
                    x=[_as_datetime(a.get("published") or a.get("seendate")) for a in items],
                    y=[float(a["compound"]) for a in items],
                    mode="markers",
                    name=label,
                    marker={"color": COLORS[label], "size": 9, "opacity": 0.85},
                    hovertext=[str(a.get("title")) for a in items],
                    hoverinfo="text+x+y",
                )
            )
        fig.add_hline(y=0, line_color=ui.MUTED)
        fig.update_layout(yaxis_title="VADER compound", xaxis_title="เวลาที่พบข่าว")
        times = [
            _as_datetime(a.get("published") or a.get("seendate"))
            for a in scoped
            if _as_datetime(a.get("published") or a.get("seendate")) is not None
        ]
        if times:
            ui.set_date_range(fig, pd.DatetimeIndex(times))
        ui.show_plot(fig, height=400)
    else:
        st.info("ข่าวชุดนี้ไม่มีข้อมูลเวลา จึงไม่สามารถแสดง Timeline ได้")
    st.caption(f"ช่วงเวลาที่เลือก: {timeline}")

    ui.section_title("ตารางข่าวพร้อมคะแนน Sentiment")
    table = []
    for article in sorted(scored, key=lambda a: float(a["compound"]), reverse=True):
        table.append(
            {
                "sentiment": article["sentiment"],
                "compound": round(float(article["compound"]), 4),
                "title": article.get("title"),
                "source": article.get("source"),
                "published": article.get("published"),
                "topic": article.get("topic"),
                "url": article.get("url"),
            }
        )
    ui.dataframe(table, hide_index=True)

    ui.section_title("สรุปภาพรวมข่าวในช่วงเวลาที่เลือก")
    ui.note(
        f"ในข่าว {summary['total']:,} ชิ้นที่ได้รับคะแนน พบ Positive {counts['Positive']:,} "
        f"Neutral {counts['Neutral']:,} และ Negative {counts['Negative']:,} "
        f"คะแนนเฉลี่ย {summary['average']:+.3f} หมวดหมู่ที่เด่นที่สุดคือ {summary['dominant']} "
        f"จำนวนข่าวที่ไม่ได้คะแนนและถูกตัดออกจากสัดส่วน: {skipped:,} "
        "ค่าเหล่านี้สะท้อนโทน headline ไม่ได้พิสูจน์ว่าราคาหุ้นจะเคลื่อนไหวตาม"
    )
    st.warning(sentiment.MODEL_NOTE)
