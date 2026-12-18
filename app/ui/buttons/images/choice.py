from app.ui.widgets.metal_button import MetalButton


def create_button(label, icon, *, checked=False):
    button = MetalButton(label, icon)
    button.setCheckable(True)
    button.setProperty('choice', True)
    button.setChecked(checked)
    button.toggled.connect(button.update)
    return button
