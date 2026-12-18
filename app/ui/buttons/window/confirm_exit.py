from app.ui.widgets.metal_button import MetalButton


def create_button(dialog):
    button = MetalButton('JA, BEENDEN', 'power')
    button.setMinimumWidth(140)
    button.setAutoDefault(False)
    button.clicked.connect(dialog.accept)
    return button
