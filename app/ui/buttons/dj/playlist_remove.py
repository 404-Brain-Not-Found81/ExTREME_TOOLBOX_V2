from app.ui.widgets.metal_button import MetalButton


def create_button(action):
    button = MetalButton('', 'trash', compact=True)
    button.setMinimumSize(40, 40)
    button.setToolTip('Ausgewählte Titel entfernen')
    button.setAccessibleName('Ausgewählte Titel entfernen')
    button.clicked.connect(action)
    return button
