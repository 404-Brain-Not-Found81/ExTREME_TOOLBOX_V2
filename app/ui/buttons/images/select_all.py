from app.ui.widgets.metal_button import MetalButton


def create_button(page):
    button = MetalButton('ALLE AUSWÄHLEN', 'check_all')
    button.clicked.connect(page.select_all)
    return button
