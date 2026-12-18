from app.ui.widgets.metal_button import MetalButton


def create_button(dialog):
    button = MetalButton('ABBRECHEN', 'close')
    button.setMinimumWidth(140)
    button.setAutoDefault(True); button.setDefault(True)
    button.clicked.connect(dialog.reject)
    return button
