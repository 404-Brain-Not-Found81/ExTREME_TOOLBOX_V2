from app.ui.widgets.metal_button import MetalButton


def create_button(page):
    button = MetalButton('ALLE ENTFERNEN', 'trash')
    button.clicked.connect(page.remove_all)
    return button
