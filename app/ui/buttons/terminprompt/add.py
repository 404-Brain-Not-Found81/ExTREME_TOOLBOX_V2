from app.ui.widgets.metal_button import MetalButton

def create_button(page):
    button = MetalButton('TERMIN HINZUFÜGEN', 'check')
    button.setProperty('imageAction', True)
    button.setMinimumHeight(44)
    button.clicked.connect(lambda: page.add_appointment())
    return button
