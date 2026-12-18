from app.ui.widgets.metal_button import MetalButton


def create_button(action):
    button = MetalButton('', 'playlist_clear', compact=True)
    button.setMinimumSize(40, 40)
    button.setToolTip('Gesamte Playlist entfernen')
    button.setAccessibleName('Gesamte Playlist entfernen')
    button.clicked.connect(action)
    return button
