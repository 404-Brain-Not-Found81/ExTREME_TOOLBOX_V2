from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel, QCheckBox, QSizePolicy, QGraphicsOpacityEffect


def readable_size(size):
    if size < 1024:
        return f'{size} B'
    if size < 1024**2:
        return f'{size/1024:.1f} KiB'
    return f'{size/1024**2:.2f} MiB'


class ImageCard(QFrame):
    def __init__(self, path, on_selection):
        super().__init__()
        self.setObjectName('imageCard')
        self.path = path; self.output_stem = None; self.crop = None; self.original_bytes = 0; self.pixel_count = 1
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumWidth(140)
        layout = QVBoxLayout(self); layout.setContentsMargins(10, 9, 10, 9); layout.setSpacing(6)
        top = QHBoxLayout()
        self.checkbox = QCheckBox('Ausgewählt'); self.checkbox.setChecked(True)
        self.checkbox.setAccessibleName(f'Bild auswählen: {path.name}')
        top.addWidget(self.checkbox); top.addStretch(1)
        self.format = QLabel('—'); self.format.setObjectName('imageFormat'); top.addWidget(self.format)
        layout.addLayout(top)
        self.preview = QLabel('Vorschau wird geladen …'); self.preview.setObjectName('imagePreview')
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter); self.preview.setFixedHeight(132)
        self.preview.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.preview.setWordWrap(True); layout.addWidget(self.preview)
        self.name = QLabel(path.name); self.name.setObjectName('imageName'); self.name.setWordWrap(True)
        self.name.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.name.setToolTip(str(path)); layout.addWidget(self.name)
        self.details = QLabel('Dateigröße: —\nAuflösung: —'); self.details.setWordWrap(True); layout.addWidget(self.details)
        self.status = QLabel('Wird geladen …'); self.status.setObjectName('imageStatus'); self.status.setWordWrap(True)
        self.status.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred); layout.addWidget(self.status)
        self.pixmap = QPixmap()
        self.dim = QGraphicsOpacityEffect(self); self.dim.setOpacity(1.0); self.setGraphicsEffect(self.dim)
        self.checkbox.toggled.connect(self._selection_style)
        self.checkbox.toggled.connect(on_selection)
        self._selection_style(True)

    def _selection_style(self, checked):
        self.checkbox.setText('Ausgewählt' if checked else 'Nicht ausgewählt')
        self.setProperty('selected', checked)
        self.dim.setOpacity(1.0 if checked else 0.62)
        self.dim.setEnabled(not checked)
        self.style().unpolish(self); self.style().polish(self); self.update()

    def set_output_stem(self, stem):
        self.output_stem = None if stem == self.path.stem else stem
        self.name.setText((self.output_stem or self.path.stem) + self.path.suffix)
        self.checkbox.setAccessibleName(f'Bild auswählen: {self.name.text()}')
        if not self.pixmap.isNull(): self.set_status(self.edit_status())

    def set_result(self, result):
        fmt, size, bytes_, thumbnail = result
        self.original_bytes = bytes_; self.pixel_count = max(1, size[0]*size[1])
        self.format.setText(fmt)
        self.details.setText(f'Originalgröße: {readable_size(bytes_)}\nAuflösung: {size[0]} × {size[1]} px')
        self.pixmap.loadFromData(thumbnail, 'PNG'); self._fit_preview()
        self.set_status(self.edit_status())

    def edit_status(self):
        return 'Bereit' + (' · Ausgabename geändert' if self.output_stem else '') + (' · zugeschnitten' if self.crop else '')

    def _fit_preview(self):
        if not self.pixmap.isNull():
            self.preview.setPixmap(self.pixmap.scaled(QSize(max(1, self.preview.width()-4), 128),
                Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'pixmap'): self._fit_preview()

    def set_status(self, message, tooltip=None):
        self.status.setText(message); self.status.setToolTip(tooltip or message)
        if self.pixmap.isNull() and message != 'Wird geladen …':
            self.preview.setText('Keine Vorschau verfügbar')
