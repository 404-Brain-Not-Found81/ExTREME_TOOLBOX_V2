from app.ui.widgets.metal_button import MetalButton


def create_button(deck):
    button = MetalButton('', 'pause', compact=True)
    button.setMinimumSize(44, 44)
    button.setProperty('largeIcon', True)
    button.setToolTip('PAUSE'); button.setAccessibleName('PAUSE')
    button.clicked.connect(lambda: deck.command('pause'))
    return button
