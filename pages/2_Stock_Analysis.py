from utils import ui
from views import stock_analysis

ui.configure("NVDA Insight – Price Analysis")
ui.render_sidebar("วิเคราะห์ราคาหุ้น")
stock_analysis.render()
