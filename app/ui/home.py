from PySide6.QtCore import Qt, QEvent, QTimer, QElapsedTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QWidget,QVBoxLayout,QGridLayout,QLabel,QScrollArea,QFrame
from app.config import LOGOS, TOOL_BUTTON_SIZE
from .buttons.tools.registry import sorted_buttons, NEW_BUTTON


class Home(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        outer=QVBoxLayout(self); outer.setContentsMargins(0,0,0,0)
        self.scroll=QScrollArea(); self.scroll.setWidgetResizable(True); self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(self.scroll)
        body=QWidget(); body.setObjectName('homeBody'); self.scroll.setWidget(body)
        layout=QVBoxLayout(body); layout.setContentsMargins(24,22,24,24); layout.setSpacing(20)
        layout.addStretch(1)
        self.logo=QLabel(); self.logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.original=QPixmap(str(LOGOS/'Logo_1.webp'))
        if self.original.isNull():
            raise RuntimeError("Logo_1.webp konnte nicht geladen werden.")
        # Crop transparent display padding only; preserve the original file.
        self.logo_source=self.original.copy(40,245,1620,465) if self.original.width()==1672 and self.original.height()==941 else self.original
        layout.addWidget(self.logo,0,Qt.AlignmentFlag.AlignHCenter)
        self.grid=QGridLayout(); self.grid.setHorizontalSpacing(14); self.grid.setVerticalSpacing(17)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        layout.addLayout(self.grid)
        self.tiles=[]
        for button in sorted_buttons():
            if parent is not None and button.isEnabled():
                from .buttons.tools.registry import CONNECTORS
                CONNECTORS[button.text()](button, parent)
            if not button.isEnabled(): button.set_tool_badge('Coming Soon')
            elif button.text()==NEW_BUTTON: button.set_tool_badge('NEW')
            self.tiles.append(button)
        self.columns=0
        self._logo_width=0
        self.scroll.viewport().installEventFilter(self)
        layout.addStretch(2)
        # One shared timer, only repaint visible badge regions while Home is displayed.
        self.badge_clock=QElapsedTimer()
        self.badge_timer=QTimer(self); self.badge_timer.setInterval(80)
        self.badge_timer.timeout.connect(self._animate_badges)
        QTimer.singleShot(0,self._reflow)

    def showEvent(self,event):
        super().showEvent(event)
        self.badge_clock.start(); self.badge_timer.start(); self._reflow()

    def hideEvent(self,event):
        self.badge_timer.stop()
        super().hideEvent(event)

    def _animate_badges(self):
        if not self.isVisible() or self.window().isMinimized(): return
        phase=(self.badge_clock.elapsed()%3600)/3600
        for button in self.tiles:
            if button.tool_badge and not button.visibleRegion().isEmpty():
                button.set_badge_phase(phase)

    def _reflow(self):
        if not hasattr(self,'tiles'): return
        spacing=self.grid.horizontalSpacing()
        columns=max(1,min(len(self.tiles),(self.scroll.viewport().width()-48+spacing)//(TOOL_BUTTON_SIZE+spacing)))
        if columns!=self.columns:
            self.columns=columns
            for tile in self.tiles: self.grid.removeWidget(tile)
            for i,tile in enumerate(self.tiles): self.grid.addWidget(tile,i//columns,i%columns,Qt.AlignmentFlag.AlignHCenter)
        width=max(100,min(1100,self.scroll.viewport().width()-48))
        if width != self._logo_width:
            self._logo_width=width
            size=self.logo_source.scaled(width,260,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
            self.logo.setPixmap(size)

    def eventFilter(self,watched,event):
        if watched is self.scroll.viewport() and event.type()==QEvent.Type.Resize:
            self._reflow()
        return super().eventFilter(watched,event)
