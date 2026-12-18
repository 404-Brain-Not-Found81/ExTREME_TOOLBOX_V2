from app.ui.widgets.metal_button import MetalButton
from app.config import TOOL_BUTTON_SIZE

def create_button():
    button = MetalButton('TERMINPROMPT', 'calendar', compact=True, lines='TERMIN\nPROMPT')
    button.setFixedSize(TOOL_BUTTON_SIZE, TOOL_BUTTON_SIZE)
    button.setToolTip('TERMINPROMPT')
    return button


def connect_button(button, main):
    def open_page():
        from app.tools.terminprompt.page import TerminPromptPage
        main.open_tool(TerminPromptPage())
    button.clicked.connect(open_page)
