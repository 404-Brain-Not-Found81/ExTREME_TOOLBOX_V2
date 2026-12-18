from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QHBoxLayout, QBoxLayout, QWidget, QSizePolicy, QLabel
from .widgets.metal_panel import MetalPanel
from .widgets.badge import badge
from .widgets.media_status import MediaStatus
from .buttons.window.exit import create_button


class Footer(MetalPanel):
    def __init__(self, window):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.row = QBoxLayout(QBoxLayout.Direction.TopToBottom, self)
        self.row.setContentsMargins(10,6,10,6); self.row.setSpacing(6)
        self.left = QWidget(); left = QHBoxLayout(self.left); left.setContentsMargins(0,0,0,0); left.setSpacing(6)
        left.addWidget(MediaStatus(window.media, 'ffmpeg')); left.addWidget(MediaStatus(window.media, 'libmpv')); left.addStretch()
        self.right = QWidget(); right = QHBoxLayout(self.right); right.setContentsMargins(0,0,0,0); right.setSpacing(8)
        self.credit = QLabel('Created by 404-Brain-Not-Found81@AndreasKerschhofer')
        self.credit.setTextFormat(Qt.TextFormat.PlainText)
        self.credit.setWordWrap(True)
        self.credit.setMinimumWidth(0)
        self.credit.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.credit.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.credit.setStyleSheet('QLabel { color: #e6c6b8; font-size: 11px; font-weight: bold; background: transparent; padding: 2px 4px; }')
        self.credit.setToolTip(self.credit.text())
        right.addWidget(self.credit, 1); right.addWidget(badge('BETA_VERSION','beta')); right.addWidget(create_button(window))
        self.row.addWidget(self.left,1); self.row.addWidget(self.right,1)
        self.setFixedHeight(92)

    def minimumSizeHint(self):
        return QSize(max(self.left.minimumSizeHint().width(), self.right.minimumSizeHint().width())+20, self.height())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        needed = self.left.minimumSizeHint().width()+self.right.minimumSizeHint().width()+self.credit.sizeHint().width()+26
        wide = self.width() >= needed
        direction = QBoxLayout.Direction.LeftToRight if wide else QBoxLayout.Direction.TopToBottom
        if self.row.direction() != direction:
            self.row.setDirection(direction); self.setFixedHeight(52 if wide else 92)


def create_footer(window):
    return Footer(window)
