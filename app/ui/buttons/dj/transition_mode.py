from app.ui.widgets.metal_button import MetalButton


def create_button(mode, description):
    button = MetalButton('', 'fade_'+mode, compact=True)
    button.setProperty('choice', True)
    button.setCheckable(True); button.setMinimumSize(40, 42)
    button.setProperty('largeIcon', True)
    button.setToolTip(description); button.setAccessibleName(description)
    return button
