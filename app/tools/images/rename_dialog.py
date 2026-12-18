from PySide6.QtCore import Qt, QSize
from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QScrollArea,QWidget,QMessageBox
from app.ui.widgets.metal_button import MetalButton
from .edit import validate_stem


class RenameDialog(QDialog):
    def __init__(self, page, paths, output_suffix=None):
        super().__init__(page); self.setObjectName('settingsDialog'); self.setWindowTitle('UMBENNEN – Dateinamen')
        area = page.screen().availableGeometry(); self.resize(min(750,area.width()),min(600,area.height()))
        root = QVBoxLayout(self); note = QLabel('Nur den Dateinamen ohne Endung bearbeiten. Originaldateien bleiben unverändert.'); note.setWordWrap(True); root.addWidget(note)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); body = QWidget(); scroll.setWidget(body); layout = QVBoxLayout(body)
        self.fields = {}
        for path in paths:
            row = QHBoxLayout()
            card = page.cards[path]
            preview = QLabel(); preview.setObjectName('imagePreview')
            preview.setFixedSize(100, 76); preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
            preview.setToolTip(str(path)); preview.setAccessibleName(f'Vorschau: {card.name.text()}')
            if card.pixmap.isNull():
                preview.setText('Keine\nVorschau')
            else:
                preview.setPixmap(card.pixmap.scaled(QSize(96, 72),
                    Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            row.addWidget(preview)
            field = QLineEdit(card.output_stem or path.stem); field.setMaxLength(200)
            field.setToolTip(str(path)); field.setAccessibleName(path.name)
            row.addWidget(field,1); row.addWidget(QLabel(output_suffix or path.suffix)); layout.addLayout(row); self.fields[path] = field
        layout.addStretch(); root.addWidget(scroll,1)
        save = MetalButton('SPEICHERN','save'); save.clicked.connect(self.save); root.addWidget(save)
        cancel = MetalButton('ABBRECHEN','close'); cancel.clicked.connect(self.reject); root.addWidget(cancel)
        self.changes = {}

    def save(self):
        try: self.changes = {path: validate_stem(field.text()) for path,field in self.fields.items()}
        except ValueError as exc: QMessageBox.warning(self,'Dateiname',str(exc)); return
        self.accept()
