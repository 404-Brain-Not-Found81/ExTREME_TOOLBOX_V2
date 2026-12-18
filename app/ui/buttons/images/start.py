from app.ui.widgets.metal_button import MetalButton


def create_button(page):
    button = MetalButton('LEGE LOS', 'play')
    button.clicked.connect(page.start_processing)
    return button
