from app.ui.widgets.metal_button import MetalButton
from app.config import TOOL_BUTTON_SIZE

def create_button():
    button = MetalButton('ZEICHENZÄHLER', 'count', compact=True, lines='ZEICHEN\nZÄHLER')
    button.setFixedSize(TOOL_BUTTON_SIZE, TOOL_BUTTON_SIZE)
    button.setToolTip('ZEICHENZÄHLER')
    return button


def connect_button(button, main):
    from app.tools.zeichenzaehler.page import CharacterCounterPage
    button.clicked.connect(lambda: main.open_tool(CharacterCounterPage()))
