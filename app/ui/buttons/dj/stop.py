from app.ui.widgets.metal_button import MetalButton


def create_button(deck):
    button = MetalButton('', 'stop', compact=True)
    button.setMinimumSize(44, 44)
    button.setProperty('largeIcon', True)
    button.setToolTip('STOPP'); button.setAccessibleName('STOPP')
    button.clicked.connect(lambda: deck.command('stop'))
    return button
