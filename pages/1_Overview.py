from utils import ui
from views import overview

ui.configure("NVIDIA Stock Analytics Dashboard")
ui.render_sidebar("ภาพรวม")
overview.render()
