from app.ui.widgets.metal_button import MetalButton


def create_button():
    button = MetalButton('', 'fade_now', compact=True)
    button.setMinimumSize(42,40)
    button.setProperty('largeIcon', True)
    button.setToolTip('NOW – Übergang jetzt auslösen')
    button.setAccessibleName('NOW – Übergang jetzt auslösen')
    return button
