from app.ui.widgets.metal_button import MetalButton
from app.config import TOOL_BUTTON_SIZE


def create_button():
    button = MetalButton('TEXT_WRITER', 'text', compact=True, lines='TEXT\nWRITER')
    button.setFixedSize(TOOL_BUTTON_SIZE, TOOL_BUTTON_SIZE)
    button.setToolTip('TEXT WRITER – BETA_VERSION')
    button.set_tool_badge('BETA_VERSION')
    return button


def connect_button(button, main):
    from app.tools.text_writer.page import TextWriterPage
    button.clicked.connect(lambda: main.open_tool(TextWriterPage()))
