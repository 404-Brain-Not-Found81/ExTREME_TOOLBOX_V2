from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import QLabel, QVBoxLayout, QFrame, QSizePolicy
from app.backend.media.paths import FILES, TITLES, media_directory


class MediaStatus(QFrame):
    def __init__(self, controller, kind):
        super().__init__()
        self.controller, self.kind = controller, kind
        self.setObjectName('mediaStatus')
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(38)
        layout = QVBoxLayout(self); layout.setContentsMargins(8,2,8,2); layout.setSpacing(0)
        self.title = QLabel(TITLES[kind]); self.title.setStyleSheet('font-size: 11px; font-weight: bold; border: none; background: transparent;')
        self.state = QLabel(); self.state.setTextFormat(Qt.TextFormat.PlainText)
        self.state.setStyleSheet('font-size: 10px; border: none; background: transparent;')
        self.state.setMinimumWidth(self.state.fontMetrics().horizontalAdvance('3/3 NICHT BEREIT')+4)
        layout.addWidget(self.title); layout.addWidget(self.state)
        controller.changed.connect(self.refresh)
        self.refresh()

    @Slot()
    def refresh(self):
        names = FILES[self.kind]; results = self.controller.results[self.kind]
        count = sum(results.get(name, (False, ''))[0] for name in names)
        if self.controller.checking(self.kind):
            text, top, bottom, border, fg = 'PRÜFUNG …', '#5b4528', '#281b0c', '#9d7538', '#ffe1a0'
        elif count == len(names):
            text, top, bottom, border, fg = f'{count}/{len(names)} BEREIT', '#294b38', '#102519', '#47865d', '#b9f4c8'
        else:
            text, top, bottom, border, fg = f'{count}/{len(names)} NICHT BEREIT', '#532b2b', '#290909', '#914444', '#ffc0c0'
        self.state.setText(text)
        self.setStyleSheet(f'QFrame#mediaStatus {{ background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 {top},stop:0.46 #171212,stop:1 {bottom}); border: 1px solid {border}; }} QFrame#mediaStatus QLabel {{ color: {fg}; }}')
        details = '\n'.join(f'{name}: {results.get(name, (False, "Nicht geprüft"))[1]}' for name in names)
        self.setToolTip(f'{media_directory(self.kind)}\n{details}')
        self.setAccessibleName(f'{TITLES[self.kind]} – {text}')
