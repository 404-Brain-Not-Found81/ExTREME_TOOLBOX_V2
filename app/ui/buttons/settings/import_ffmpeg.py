from PySide6.QtWidgets import QFileDialog
from app.ui.widgets.metal_button import MetalButton


def create_button(parent, controller):
    button = MetalButton('FFMPEG BIN-ORDNER AUSWÄHLEN', 'upload')
    button.setProperty('imageAction', True)
    button.setMinimumHeight(48)
    def select():
        if controller.job is not None: return
        folder = QFileDialog.getExistingDirectory(parent, 'FFmpeg – bin-Ordner mit allen drei EXE-Dateien auswählen')
        if folder:
            controller.import_files('ffmpeg', folder)
    button.clicked.connect(select)
    return button
