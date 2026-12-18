from app.ui.widgets.metal_button import MetalButton
from app.config import TOOL_BUTTON_SIZE

def create_button():
    button = MetalButton('MP3_TRIMMER', 'audio', compact=True, lines='MP3_\nTRIMMER')
    button.setFixedSize(TOOL_BUTTON_SIZE, TOOL_BUTTON_SIZE)
    button.setToolTip('MP3_TRIMMER')
    return button


def connect_button(button, main):
    from app.tools.trimmer.page import TrimmerPage
    button.clicked.connect(lambda: main.open_tool(TrimmerPage()))
