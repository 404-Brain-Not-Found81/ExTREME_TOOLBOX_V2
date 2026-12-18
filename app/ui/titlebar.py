from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QWidget, QSizePolicy
from app.config import NAME,VERSION,LOGOS
from .widgets.draggable_panel import DraggablePanel
from .buttons.window import minimize,fullscreen,close,settings


def create_titlebar(window):
    panel=DraggablePanel(); panel.setFixedHeight(52)
    layout=QGridLayout(panel); layout.setContentsMargins(12,6,8,6); layout.setSpacing(6)
    icon=QLabel(); icon.setPixmap(QIcon(str(LOGOS/'Logo_2.ico')).pixmap(32,32)); icon.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    icon.setMinimumWidth(32)
    title=QLabel(f'{NAME}  |  {VERSION}'); title.setAlignment(Qt.AlignmentFlag.AlignCenter); title.setStyleSheet('font-weight: bold; font-size: 15px; color: #eeeeee;')
    title.setWordWrap(True); title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
    title.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    controls=QWidget(); row=QHBoxLayout(controls); row.setContentsMargins(0,0,0,0); row.setSpacing(4)
    window.fullscreen_button=fullscreen.create_button(window)
    for b in (minimize.create_button(window),window.fullscreen_button,close.create_button(window),settings.create_button(window)): row.addWidget(b)
    layout.addWidget(icon,0,0); layout.addWidget(title,0,1); layout.addWidget(controls,0,2)
    layout.setColumnMinimumWidth(0,32); layout.setColumnMinimumWidth(2,166); layout.setColumnStretch(0,1); layout.setColumnStretch(1,3); layout.setColumnStretch(2,1)
    return panel
