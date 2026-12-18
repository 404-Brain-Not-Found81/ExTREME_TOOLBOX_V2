from PySide6.QtWidgets import QDialog
from app.ui.exit_dialog import ExitDialog


def run(window):
    """The footer requires explicit confirmation before global shutdown."""
    dialog = ExitDialog(window)
    try:
        confirmed = dialog.exec() == QDialog.DialogCode.Accepted
    finally:
        dialog.deleteLater()
    if confirmed:
        window.request_exit()
