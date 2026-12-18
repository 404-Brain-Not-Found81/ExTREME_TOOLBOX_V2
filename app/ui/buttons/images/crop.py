from app.ui.widgets.metal_button import MetalButton


def create_button(page):
    button = MetalButton('ZUSCHNEIDEN','crop')
    button.clicked.connect(page.crop_images)
    return button
