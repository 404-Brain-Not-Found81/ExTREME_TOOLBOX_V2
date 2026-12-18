from app.ui.widgets.metal_button import MetalButton


def create_button():
    button = MetalButton('', 'power', compact=True)
    button.setProperty('choice', True); button.setCheckable(True)
    button.setMinimumSize(42,40)
    button.setChecked(True)
    button.setProperty('largeIcon', True)
    button.setToolTip('Übergänge aktivieren / deaktivieren')
    button.setAccessibleName('Übergänge aktivieren / deaktivieren')
    return button
