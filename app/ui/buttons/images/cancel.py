from app.ui.widgets.metal_button import MetalButton


def create_button(page):
    button = MetalButton('ABBRECHEN', 'close')
    button.clicked.connect(page.cancel_processing)
    return button
