from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QGroupBox
from app.backend.media.paths import FILES, TITLES, media_directory
from app.ui.widgets.accordion import Accordion
from . import import_ffmpeg, import_libmpv


class MediaSettings(QWidget):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.labels = {}
        self.buttons = []
        layout = QVBoxLayout(self); layout.setContentsMargins(8,8,8,8)
        notice = QLabel('Nur vertrauenswürdige Windows-Builds auswählen. Zur Funktionsprüfung werden die EXE-Dateien gestartet und die DLL in einem separaten Prozess geladen.'); notice.setWordWrap(True); layout.addWidget(notice)
        for kind, module in (('ffmpeg', import_ffmpeg), ('libmpv', import_libmpv)):
            group = QGroupBox(TITLES[kind]); inner = QVBoxLayout(group)
            instruction = QLabel('Den bin-Ordner mit ffmpeg.exe, ffplay.exe und ffprobe.exe auswählen.' if kind == 'ffmpeg' else 'Die Datei libmpv-2.dll aus ihrem Verzeichnis auswählen.'); instruction.setWordWrap(True); inner.addWidget(instruction)
            button = module.create_button(self, controller); self.buttons.append(button); inner.addWidget(button)
            for name in FILES[kind]:
                label = QLabel(); label.setTextFormat(Qt.TextFormat.PlainText); label.setWordWrap(True)
                inner.addWidget(label); self.labels[kind, name] = label
            layout.addWidget(group)
        self.message = QLabel(); self.message.setTextFormat(Qt.TextFormat.PlainText); self.message.setWordWrap(True); layout.addWidget(self.message)
        controller.changed.connect(self.refresh)
        self.refresh()

    @Slot()
    def refresh(self):
        busy = self.controller.job is not None
        for button in self.buttons: button.setEnabled(not busy)
        for (kind, name), label in self.labels.items():
            if self.controller.checking(kind):
                text, color = 'Prüfung läuft …', '#e7bf78'
            else:
                ok, detail = self.controller.results[kind].get(name, (False, 'Nicht geprüft'))
                text, color = ('BEREIT', '#a4e7b5') if ok else (detail, '#f2a5a5')
            label.setText(f'{name} – {text}')
            label.setToolTip(str(media_directory(kind) / name) + '\n' + str(self.controller.results[kind].get(name, (False, ''))[1]))
            label.setStyleSheet(f'color: {color};')
        self.message.setText(self.controller.message)
        self.message.setVisible(bool(self.controller.message))
        self.message.setStyleSheet('color: #f2a5a5;')
        self.updateGeometry()


def create_accordion(main):
    return Accordion('FFMPEG_&_LIBMPV-2', 'settings', body=MediaSettings(main.media))
