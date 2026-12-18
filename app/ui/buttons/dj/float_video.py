from app.ui.widgets.metal_button import MetalButton


def create_button(dock):
    button = MetalButton('', 'dock_out', compact=True)
    button.setFixedSize(36, 36)
    def update(floating):
        button.icon_name = 'dock_in' if floating else 'dock_out'
        text = 'VIDEO ANDOCKEN' if floating else 'VIDEO ABDOCKEN'
        button.setToolTip(text); button.setAccessibleName(text); button.update()
    button.clicked.connect(dock.toggle_floating)
    dock.topLevelChanged.connect(update)
    update(dock.isFloating())
    return button
