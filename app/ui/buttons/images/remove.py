from app.ui.widgets.metal_button import MetalButton


def create_button(page):
    button = MetalButton('AUSWAHL ENTFERNEN', 'close')
    button.clicked.connect(page.remove_selected)
    return button
