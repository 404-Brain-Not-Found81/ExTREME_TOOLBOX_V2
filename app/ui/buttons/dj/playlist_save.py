from app.ui.widgets.metal_button import MetalButton


def create_button(action):
    button = MetalButton('', 'save', compact=True)
    button.setFixedSize(34, 34)
    button.setToolTip('PLAYLIST_SPEICHERN')
    button.setAccessibleName('PLAYLIST_SPEICHERN')
    button.clicked.connect(action)
    return button
