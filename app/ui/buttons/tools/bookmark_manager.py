from app.ui.widgets.metal_button import MetalButton
from app.config import TOOL_BUTTON_SIZE

def create_button():
    button = MetalButton('BOOKMARK_MANAGER', 'bookmark', compact=True, lines='BOOKMARK_\nMANAGER')
    button.setFixedSize(TOOL_BUTTON_SIZE, TOOL_BUTTON_SIZE)
    button.setToolTip('BOOKMARK_MANAGER')
    return button


def connect_button(button, main):
    from app.tools.web.page import WebToolPage
    button.clicked.connect(lambda: main.open_tool(WebToolPage("bookmark")))
