from app.ui.widgets.metal_button import MetalButton


def create_button(deck):
    button = MetalButton('', 'play', compact=True)
    button.setMinimumSize(44, 44)
    button.setProperty('largeIcon', True)
    button.setToolTip('PLAY'); button.setAccessibleName('PLAY')
    button.clicked.connect(lambda: deck.command('start'))
    return button
