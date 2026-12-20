"""Main entry point for the NVIDIA Stock Analytics Dashboard.

The sidebar radio is the primary navigation. Streamlit also discovers the six
files under pages/ so every page can be opened directly by URL.
"""

import streamlit as st

from utils import ui
from views import (
    overview,
    prediction,
    sentiment_analysis,
    stock_analysis,
    technical_analysis,
    global_news,
)

ui.configure("NVIDIA Stock Analytics Dashboard")
ui.render_sidebar("ภาพรวม")

RENDERERS = {
    "ภาพรวม": overview.render,
    "วิเคราะห์ราคาหุ้น": stock_analysis.render,
    "วิเคราะห์ทางเทคนิค": technical_analysis.render,
    "ข่าวโลก": global_news.render,
    "วิเคราะห์ Sentiment": sentiment_analysis.render,
    "ทำนายด้วย Machine Learning": prediction.render,
}

selected = str(st.session_state.get("nvda_nav", "ภาพรวม"))
RENDERERS.get(selected, overview.render)()
