from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel
from app.config import NAME
from .buttons.window import cancel_exit, confirm_exit


class ExitDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName('settingsDialog')
        self.setWindowTitle(f'{NAME} – Beenden')
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)
        self.setMinimumWidth(340)
        root = QVBoxLayout(self); root.setContentsMargins(18,18,18,18); root.setSpacing(12)
        title = QLabel('PROGRAMM BEENDEN?'); title.setStyleSheet('font-size: 15px; font-weight: bold;')
        root.addWidget(title)
        note = QLabel('Möchtest du ExTREME_TOOLBOX tatsächlich beenden? Laufende Aufgaben werden beim Bestätigen abgebrochen.'); note.setWordWrap(True)
        root.addWidget(note)
        actions = QHBoxLayout(); actions.addStretch(1)
        cancel = cancel_exit.create_button(self); confirm = confirm_exit.create_button(self)
        actions.addWidget(cancel); actions.addWidget(confirm); root.addLayout(actions)
        cancel.setFocus()
