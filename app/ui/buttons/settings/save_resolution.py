from app.ui.widgets.metal_button import MetalButton


def create_button(callback):
    button = MetalButton('STANDARD SPEICHERN', 'save')
    button.clicked.connect(callback)
    return button
