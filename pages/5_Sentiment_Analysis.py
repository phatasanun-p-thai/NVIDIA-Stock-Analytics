from utils import ui
from views import sentiment_analysis

ui.configure("NVDA Insight – Sentiment Analysis")
ui.render_sidebar("วิเคราะห์ Sentiment")
sentiment_analysis.render()
