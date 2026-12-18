from app.ui.widgets.metal_button import MetalButton
from app.actions.fullscreen import run

def create_button(window):
    button = MetalButton('VOLLBILD', 'fullscreen', compact=True)
    button.setFixedSize(38, 36)
    button.clicked.connect(lambda: run(window))
    return button
