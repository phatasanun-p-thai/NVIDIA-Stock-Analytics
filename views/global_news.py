"""Global News Intelligence page powered by the GDELT DOC API."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from utils import news_api, ui
from views import news_common


def render() -> None:
    ui.page_header(
        "INTELLIGENCE",
        "Global News Intelligence",
        "รวบรวมข่าวจริงจาก GDELT DOC 2.0 · ไม่ต้องใช้ API Key · กรองภาษาอังกฤษเพื่อให้ VADER ทำงานได้",
        ticker="GDELT DOC API",
    )

    topics, timespan, keyword, limit = news_common.news_controls()
    if ui.button("โหลดข่าวใหม่จาก GDELT", width="content"):
        st.cache_data.clear()
        st.rerun()

    articles = news_common.load_news(topics, timespan, keyword, limit)
    if not articles:
        st.warning("ไม่พบข่าวในเงื่อนไขที่เลือก หรือ GDELT ยังไม่ตอบสนอง ไม่มีการสร้างข่าวจำลอง")
        return

    frame = pd.DataFrame(articles)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("ข่าวทั้งหมด", f"{len(frame):,}")
    c2.metric("หัวข้อที่ติดตาม", len(topics))
    c3.metric("สำนักข่าวไม่ซ้ำ", frame["source"].nunique())
    c4.metric("ประเทศไม่ซ้ำ", frame["country"].nunique())

    st.markdown("---")
    for article in articles[:40]:
        title = html.escape(str(article.get("title") or "(ไม่มีหัวข้อข่าว)"), quote=True)
        url = html.escape(str(article.get("url") or ""), quote=True)
        title_html = f'[{title}]({url})' if url else title
        st.markdown(
            f"""
            <div class="news-card">
              <div style="font-size:0.98rem;font-weight:600;">{title_html}</div>
              <div class="news-meta">
                {article.get('published') or article.get('seendate') or 'ไม่ระบุวันที่'}
                · {article.get('source', 'ไม่ระบุสำนักข่าว')}
                · {article.get('country', 'ไม่ระบุ')}
                · {article.get('topic', '-')}
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if url:
            st.caption(f"URL ต้นทาง: {url}")

    with st.expander("ตารางข่าวทั้งหมด (สามารถค้นหาและเรียงลำดับได้)"):
        display = frame[["title", "published", "source", "country", "topic", "url"]].rename(
            columns={
                "title": "หัวข้อข่าว",
                "published": "วันที่เผยแพร่/พบข่าว",
                "source": "สำนักข่าว",
                "country": "ประเทศ",
                "topic": "หัวข้อ",
                "url": "URL",
            }
        )
        ui.dataframe(display, hide_index=True)

    st.caption("GDELT reported date คือเวลาที่พบข่าว (seendate) อาจไม่ตรงกับเวลาเผยแพร่ต้นฉบับทุกครั้ง")
