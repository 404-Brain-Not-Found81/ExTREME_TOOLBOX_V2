from app.ui.widgets.metal_button import MetalButton


def create_button(page):
    button = MetalButton('ALLE ABWÄHLEN', 'uncheck_all')
    button.clicked.connect(page.deselect_all)
    return button
