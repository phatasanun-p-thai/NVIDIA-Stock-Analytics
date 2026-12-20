"""Shared GDELT controls for the News and Sentiment pages."""

from __future__ import annotations

from typing import List, Tuple

import streamlit as st

from utils import news_api


def news_controls() -> Tuple[Tuple[str, ...], str, str, int]:
    """Render shared news filters and return normalized query arguments."""
    with st.expander("ตัวเลือกการค้นหาข่าว (GDELT DOC API)", expanded=True):
        col1, col2 = st.columns([1, 2])
        with col1:
            span_label = st.selectbox(
                "ช่วงเวลา",
                list(news_api.TIMESPAN_OPTIONS.keys()),
                key="gdelt_timespan",
                index=1,
            )
            limit = st.slider("ข่าวสูงสุดต่อหัวข้อ", 20, 150, 60, step=20, key="gdelt_max")
        with col2:
            topics: List[str] = st.multiselect(
                "หัวข้อที่ติดตาม",
                list(news_api.TOPICS),
                default=["NVIDIA", "Artificial Intelligence", "GPU", "Semiconductor"],
                key="gdelt_topics",
            )
            keyword = st.text_input(
                "Keyword เพิ่มเติม (ไม่บังคับ)",
                key="gdelt_keyword",
                placeholder="เช่น earnings, export, Blackwell",
            )

    if not topics:
        st.warning("กรุณาเลือกหัวข้อข่าวอย่างน้อย 1 หัวข้อ")
    return tuple(topics), news_api.TIMESPAN_OPTIONS[span_label], keyword.strip(), limit


def load_news(topics, timespan, keyword, limit) -> list:
    """Fetch news and surface API errors without fabricating fallback data."""
    if not topics:
        return []
    try:
        return news_api.fetch_news_for_topics(topics, timespan, keyword, limit)
    except news_api.NewsFetchError as exc:
        st.error(f"ไม่สามารถดึงข่าวจาก GDELT ได้: {exc}")
        st.info("ตรวจสอบการเชื่อมต่ออินเทอร์เน็ต แล้วกด Refresh ข้อมูลที่ Sidebar")
        return []
    except Exception as exc:
        st.error(f"เกิดข้อผิดพลาดในการประมวลผลข่าว: {type(exc).__name__}: {exc}")
        return []
