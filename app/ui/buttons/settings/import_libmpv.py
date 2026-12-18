from PySide6.QtWidgets import QFileDialog
from app.ui.widgets.metal_button import MetalButton


def create_button(parent, controller):
    button = MetalButton('LIBMPV-2.DLL AUSWÄHLEN', 'upload')
    button.setProperty('imageAction', True)
    button.setMinimumHeight(48)
    def select():
        if controller.job is not None: return
        file, _ = QFileDialog.getOpenFileName(parent, 'libmpv-2.dll auswählen', '', 'libmpv-2.dll (libmpv-2.dll)')
        if file:
            controller.import_files('libmpv', file)
    button.clicked.connect(select)
    return button
