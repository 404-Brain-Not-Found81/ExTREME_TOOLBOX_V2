from PySide6.QtWidgets import (QWidget, QVBoxLayout, QBoxLayout, QLabel, QButtonGroup,
    QGroupBox, QProgressBar, QScrollArea)
from PySide6.QtCore import QSize
from .options import ImageOptions
from app.ui.buttons.images import start, cancel, choice, archive


class Choices(QWidget):
    """Exclusive, animated metal buttons with a stable underlying value."""
    def __init__(self, entries, default, *, horizontal=False):
        super().__init__()
        self.horizontal = horizontal
        layout = QBoxLayout(QBoxLayout.Direction.TopToBottom, self)
        layout.setContentsMargins(0,0,0,0); layout.setSpacing(5)
        self.group = QButtonGroup(self); self.group.setExclusive(True)
        self.buttons = {}
        for label, value, icon in entries:
            button = choice.create_button(label, icon, checked=value == default)
            button.setMinimumHeight(44 if horizontal else 46)
            if horizontal:
                button.setMinimumWidth(84)
                button.setProperty('shortChoice', True)
            else:
                button.setMinimumWidth(0)
            self.group.addButton(button); self.buttons[value] = button; layout.addWidget(button, 1)

    def minimumSizeHint(self):
        if self.horizontal:
            return QSize(84, self.layout().minimumSize().height())
        return super().minimumSizeHint()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.horizontal:
            width = len(self.buttons)*84 + (len(self.buttons)-1)*self.layout().spacing()
            direction = QBoxLayout.Direction.LeftToRight if self.width() >= width else QBoxLayout.Direction.TopToBottom
            if self.layout().direction() != direction:
                self.layout().setDirection(direction); self.updateGeometry()

    def value(self):
        return next(value for value, button in self.buttons.items() if button.isChecked())


class Controls(QScrollArea):
    def __init__(self, page):
        super().__init__(); self.setWidgetResizable(True); self.setMinimumWidth(0)
        body = QWidget(); layout = QVBoxLayout(body)
        layout.setContentsMargins(10, 10, 10, 10)
        convert = QGroupBox('BILD KONVERTIEREN'); group = QVBoxLayout(convert)
        self.format = Choices([
            ('ORIGINALFORMAT', 'ORIGINAL', 'image'), ('PNG', 'PNG', 'image'),
            ('JPEG', 'JPEG', 'image'), ('JPG', 'JPG', 'image'), ('WEBP', 'WEBP', 'image'),
            ('ICO (Windows-Icon)', 'ICO', 'resolution')], ImageOptions().format)
        group.addWidget(self.format)
        self.alpha_label = QLabel('Hintergrund'); group.addWidget(self.alpha_label)
        self.alpha = Choices([('MIT TRANSPARENTEM HINTERGRUND', True, 'alpha'),
                              ('OHNE TRANSPARENTEN HINTERGRUND', False, 'image')], True)
        for button in self.alpha.buttons.values(): button.setMinimumHeight(60)
        group.addWidget(self.alpha)
        self.format_note = QLabel(); self.format_note.setWordWrap(True); group.addWidget(self.format_note)
        layout.addWidget(convert)
        compress = QGroupBox('BILD KOMPRIMIEREN'); group = QVBoxLayout(compress)
        self.compression = Choices([('KOMPRIMIERUNG AKTIV', True, 'compress'),
                                    ('OHNE KOMPRIMIERUNG', False, 'close')], True)
        group.addWidget(self.compression)
        self.percent = Choices([(f'{p} %', p, 'compress') for p in (20, 50, 80)], 50, horizontal=True)
        group.addWidget(self.percent)
        note = QLabel('Ziel: Dateigröße gegenüber dem Original verringern. Die gewählte Qualitätsgrenze hat Vorrang.'); note.setWordWrap(True); group.addWidget(note)
        quality = QGroupBox('QUALITÄTSSCHUTZ'); quality_layout = QVBoxLayout(quality)
        self.quality = Choices([('ADAPTIV · SSIM ≥ 0,98', False, 'compress'),
                                ('STRIKT VERLUSTFREI', True, 'check')], ImageOptions().strict_lossless)
        for button in self.quality.buttons.values(): button.setMinimumHeight(52)
        quality_layout.addWidget(self.quality)
        self.quality_note = QLabel(); self.quality_note.setWordWrap(True); quality_layout.addWidget(self.quality_note)
        self.compression.group.buttonClicked.connect(lambda *_: self.percent.setEnabled(self.compression.value()))
        layout.addWidget(compress); layout.addWidget(quality)
        self.destination = QLabel('Ausgabe: Desktop / ExTREM_PICS'); self.destination.setWordWrap(True); layout.addWidget(self.destination)
        self.start = start.create_button(page); self.cancel = cancel.create_button(page); self.cancel.setEnabled(False)
        layout.addWidget(self.start); layout.addWidget(self.cancel)
        self.archive = archive.create_button(page); layout.addWidget(self.archive)
        self.progress = QProgressBar(); self.progress.setRange(0, 1); self.progress.setValue(0); layout.addWidget(self.progress)
        self.status = QLabel('Bereit'); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.statistics = QLabel(); self.statistics.setWordWrap(True); layout.addWidget(self.statistics)
        layout.addStretch(1)
        self.format.group.buttonClicked.connect(self.update_format)
        self.quality.group.buttonClicked.connect(self.update_format); self.update_format()
        self.setWidget(body)

    def update_format(self, *_):
        fmt = self.format.value(); active = fmt in ('PNG', 'WEBP')
        self.alpha.setVisible(active); self.alpha_label.setVisible(active)
        if fmt == 'ICO': text = 'Nur quadratische PNG/WEBP ab 600 × 600 Pixel mit echter Transparenz. 15 Windows-Icongrößen (RGBA).'
        elif fmt in ('JPEG', 'JPG'):
            text = ('Nur pixelidentische JPEG-Ausgabe; Transparenz nicht unterstützt.' if self.quality.value() else 'JPEG/JPG ohne Alpha; Transparenz wird bewusst auf Weiß gesetzt. SSIM-Schutz nach der Vorbereitung.')
        elif active: text = 'Vorhandene Transparenz bleibt erhalten. Ohne Transparenz wird bewusst auf Weiß hinterlegt; keine automatische Freistellung.'
        else: text = 'Originalformat beibehalten (PNG, JPEG, WEBP, ICO).'
        self.format_note.setText(text)
        self.quality_note.setText('Nur pixelidentische Neukodierungen (Ausnahmen: ausdrücklich gewählte Hintergrundänderung und ICO-Skalierung).' if self.quality.value() else 'Adaptive Kodierung aus LETZ_FETZ: gemessene Farb-SSIM mindestens 0,98; geringe Pixelabweichungen möglich. Bei Formatwechsel wird bei Animationen nur das erste Bild verwendet.')

    def options(self):
        return ImageOptions(self.format.value(), self.alpha.value(), self.percent.value() if self.compression.value() else None, self.quality.value())

    def set_busy(self, busy):
        self.quality.setEnabled(not busy); self.format.setEnabled(not busy); self.alpha.setEnabled(not busy); self.compression.setEnabled(not busy)
        self.percent.setEnabled(not busy and self.compression.value()); self.start.setEnabled(not busy); self.cancel.setEnabled(busy)
