from app.ui.widgets.metal_button import MetalButton
from app.config import TOOL_BUTTON_SIZE

def create_button():
    button = MetalButton('BILD_KONVERTER/KOMPRESSOR', 'image', compact=True, lines='BILD_\nKONVERTER/\nKOMPRESSOR')
    button.setFixedSize(TOOL_BUTTON_SIZE, TOOL_BUTTON_SIZE)
    button.setToolTip('BILD_KONVERTER/KOMPRESSOR')
    return button


def connect_button(button, main):
    from app.tools.images.page import ImagePage
    button.clicked.connect(lambda: main.open_tool(ImagePage()))
