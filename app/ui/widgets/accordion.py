from PySide6.QtCore import QPropertyAnimation, QEasingCurve, Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from .metal_button import MetalButton


class Accordion(QWidget):
    def __init__(self,label,icon,parent=None, *, body=None):
        super().__init__(parent)
        layout=QVBoxLayout(self); layout.setContentsMargins(0,0,0,0); layout.setSpacing(0)
        self.button=MetalButton(label,icon)
        self.button.setCheckable(True)
        self.button.setStyleSheet('font-weight: bold;')
        self.button.setMinimumHeight(43)
        self.body=body if body is not None else QLabel('Coming Soon')
        if body is None:
            self.body.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.body.setStyleSheet('background: #171111; color: #a7a7a7; border: 1px solid #402020;')
        self.body.setMaximumHeight(0); self.body.hide()
        layout.addWidget(self.button); layout.addWidget(self.body)
        self.anim=QPropertyAnimation(self.body,b'maximumHeight',self)
        self.anim.setDuration(180); self.anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.button.toggled.connect(self.toggle)
        self.anim.finished.connect(self._finish)

    def _finish(self):
        if self.button.isChecked(): self.body.setMaximumHeight(16777215)
        else: self.body.hide()

    def toggle(self,expanded):
        self.anim.stop()
        start = self.body.height() if self.body.isVisible() else 0
        if expanded: self.body.show()
        self.anim.setStartValue(start); self.anim.setEndValue(max(48, self.body.sizeHint().height()+12) if expanded else 0); self.anim.start()
        self.button.setToolTip(self.button.text()+(' – Einklappen' if expanded else ' – Ausklappen'))
