from app.ui.widgets.metal_button import MetalButton
from app.config import TOOL_BUTTON_SIZE


def create_button():
    button = MetalButton('ANLEITUNG', 'guide', compact=True, lines='ANLEITUNG')
    button.setFixedSize(TOOL_BUTTON_SIZE, TOOL_BUTTON_SIZE)
    return button


def connect_button(button, main):
    from app.tools.guide import GuidePage
    button.clicked.connect(lambda: main.open_tool(GuidePage()))
