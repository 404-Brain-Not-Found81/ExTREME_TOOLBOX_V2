from app.ui.widgets.metal_button import MetalButton
from app.config import TOOL_BUTTON_SIZE

def create_button():
    button = MetalButton('SHORT_PROMPTS', 'prompt', compact=True, lines='SHORT_\nPROMPTS')
    button.setFixedSize(TOOL_BUTTON_SIZE, TOOL_BUTTON_SIZE)
    button.setToolTip('SHORT_PROMPTS')
    return button


def connect_button(button, main):
    from app.tools.web.page import WebToolPage
    button.clicked.connect(lambda: main.open_tool(WebToolPage("shortprompts")))
