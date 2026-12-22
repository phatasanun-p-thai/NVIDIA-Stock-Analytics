from utils import ui
from views import global_news

ui.configure("NVDA Insight — News Intelligence")
ui.render_sidebar("ข่าวโลก")
global_news.render()
