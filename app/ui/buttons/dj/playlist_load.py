from app.ui.widgets.metal_button import MetalButton


def create_button(action):
    button = MetalButton('', 'folder_open', compact=True)
    button.setFixedSize(34, 34)
    button.setToolTip('PLAYLIST_LADEN')
    button.setAccessibleName('PLAYLIST_LADEN')
    button.clicked.connect(action)
    return button
