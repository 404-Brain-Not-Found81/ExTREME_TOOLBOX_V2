from app.ui.widgets.metal_button import MetalButton
from app.actions.settings_close import run


def create_button(dialog):
    button=MetalButton('BEENDEN','close',compact=True); button.setFixedSize(38,36)
    button.clicked.connect(lambda: run(dialog))
    return button
