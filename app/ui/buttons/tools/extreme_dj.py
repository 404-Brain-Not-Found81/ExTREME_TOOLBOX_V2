from app.ui.widgets.metal_button import MetalButton
from app.config import TOOL_BUTTON_SIZE

def create_button():
    button = MetalButton('ExTREME_DJ', 'dj', compact=True, lines='ExTREME_\nDJ')
    button.setFixedSize(TOOL_BUTTON_SIZE, TOOL_BUTTON_SIZE)
    button.setToolTip('ExTREME_DJ')
    return button


def connect_button(button, main):
    def open_page():
        from app.tools.dj.page import DJPage
        page = DJPage()
        main.media.changed.connect(page._schedule_playlist)
        main.open_tool(page)
    button.clicked.connect(open_page)
