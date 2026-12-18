from app.ui.widgets.metal_button import MetalButton

def create_button(page, index):
    button = MetalButton('AUSWÄHLEN', 'calendar')
    button.setProperty('imageAction', True)
    button.setMinimumHeight(44)
    button.clicked.connect(lambda: page.open_reminder(index))
    return button
