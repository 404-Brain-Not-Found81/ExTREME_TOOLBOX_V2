from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QLabel,QWidget,QScrollArea
from .widgets.draggable_panel import DraggablePanel
from .buttons.settings import aufloesung,ansicht,userdaten,sprache,ffmpeg_libmpv
from .footer import create_footer


class SettingsDialog(QDialog):
    def __init__(self,main):
        super().__init__(main,Qt.WindowType.Dialog|Qt.WindowType.FramelessWindowHint)
        self.setWindowTitle('EINSTELLUNGEN'); self.setMinimumSize(320,260); self.resize(540,600)
        area=main.screen().availableGeometry(); self.resize(min(540,area.width()),min(600,area.height()))
        self.setModal(True); self.setObjectName('settingsDialog')
        root=QVBoxLayout(self); root.setContentsMargins(1,1,1,1); root.setSpacing(0)
        top=DraggablePanel(); top.setFixedHeight(48); row=QHBoxLayout(top)
        label=QLabel('EINSTELLUNGEN'); label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        label.setStyleSheet('font-weight:bold;'); row.addWidget(label); row.addStretch()
        from .buttons.window.settings_close import create_button
        row.addWidget(create_button(self)); root.addWidget(top)
        scroll=QScrollArea(); scroll.setWidgetResizable(True); content=QWidget()
        body=QVBoxLayout(content); body.setContentsMargins(18,18,18,18); body.setSpacing(10); scroll.setWidget(content)
        for module in (aufloesung,ansicht,userdaten,sprache,ffmpeg_libmpv): body.addWidget(module.create_accordion(main) if module in (aufloesung,ffmpeg_libmpv) else module.create_accordion())
        body.addStretch(); root.addWidget(scroll,1); root.addWidget(create_footer(main))
