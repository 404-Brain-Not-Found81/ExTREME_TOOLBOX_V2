from app.ui.widgets.metal_button import MetalButton


def create_button(dock):
    button = MetalButton('', 'fullscreen', compact=True)
    button.setFixedSize(36, 36)
    button.setToolTip('VIDEO VOLLBILD (ESC: VERLASSEN)')
    button.setAccessibleName('VIDEO VOLLBILD')
    button.setEnabled(dock.isFloating())
    button.clicked.connect(dock.toggle_fullscreen)
    dock.topLevelChanged.connect(button.setEnabled)
    return button
