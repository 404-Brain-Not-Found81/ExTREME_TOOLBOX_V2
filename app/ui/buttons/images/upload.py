from app.ui.widgets.metal_button import MetalButton


def create_button(page):
    button = MetalButton('BILDER HINZUFÜGEN', 'upload')
    button.clicked.connect(page.upload_images)
    return button
