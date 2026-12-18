from app.ui.widgets.metal_button import MetalButton


def create_button(page):
    button = MetalButton('UMBENNEN','rename')
    button.clicked.connect(page.rename_images)
    return button
