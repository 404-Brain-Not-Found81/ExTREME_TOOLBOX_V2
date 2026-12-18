from app.ui.widgets.metal_button import MetalButton
from app.actions.exit_application import run

def create_button(window):
    button = MetalButton('BEENDEN', 'power', compact=False)
    button.setFixedSize(126, 36)
    button.clicked.connect(lambda: run(window))
    return button
