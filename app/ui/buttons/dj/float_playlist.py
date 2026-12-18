from app.ui.widgets.metal_button import MetalButton


def create_button(dock):
    button = MetalButton('', 'restore', compact=True)
    button.setFixedSize(34, 34)
    def update(floating):
        button.icon_name = 'dock_in' if floating else 'dock_out'
        text = 'PLAYLIST ANDOCKEN' if floating else 'PLAYLIST ABDOCKEN'
        button.setToolTip(text); button.setAccessibleName(text); button.update()
    button.clicked.connect(dock.toggle_floating)
    dock.topLevelChanged.connect(update)
    update(dock.isFloating())
    return button
