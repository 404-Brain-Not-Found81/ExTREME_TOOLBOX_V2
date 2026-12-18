from app.ui.widgets.metal_button import MetalButton
from app.actions.open_settings import run

def create_button(window):
    button = MetalButton('EINSTELLUNGEN', 'settings', compact=True)
    button.setFixedSize(38, 36)
    button.clicked.connect(lambda: run(window))
    return button
