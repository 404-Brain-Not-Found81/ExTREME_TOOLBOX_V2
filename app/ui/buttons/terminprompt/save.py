from app.ui.widgets.metal_button import MetalButton

def create_button(page):
    button = MetalButton('SPEICHERN', 'save')
    button.setProperty('imageAction', True)
    button.setMinimumHeight(44)
    button.clicked.connect(lambda: page.save())
    return button
