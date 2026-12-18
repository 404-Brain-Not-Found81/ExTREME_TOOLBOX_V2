from app.ui.widgets.metal_button import MetalButton
from app.config import TOOL_BUTTON_SIZE

def create_button():
    button = MetalButton('MP4_CONVERTER', 'video', compact=True, lines='MP4_\nCONVERTER')
    button.setFixedSize(TOOL_BUTTON_SIZE, TOOL_BUTTON_SIZE)
    button.setToolTip('MP4_CONVERTER')
    return button


def connect_button(button, main):
    from app.tools.mp4.page import ConverterPage
    button.clicked.connect(lambda: main.open_tool(ConverterPage()))
