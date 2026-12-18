from PySide6.QtCore import QTimer, QElapsedTimer
from PySide6.QtGui import QPainter, QLinearGradient, QColor
from PySide6.QtWidgets import QWidget


class MetalPanel(QWidget):
    """Animate only the chrome strips, not the complete window or logo."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.clock = QElapsedTimer()
        self.clock.start()
        self.timer = QTimer(self)
        self.timer.setInterval(50)
        self.timer.timeout.connect(self._tick)

    def showEvent(self, event):
        super().showEvent(event)
        self.timer.start()

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def _tick(self):
        if not self.window().isMinimized(): self.update()

    def paintEvent(self, event):
        p=QPainter(self)
        gradient=QLinearGradient(0,0,0,self.height())
        for pos,color in [(0,'#383333'),(.43,'#161414'),(.47,'#0c0909'),(1,'#2A0101')]:
            gradient.setColorAt(pos,QColor(color))
        p.fillRect(self.rect(),gradient)
        phase=(self.clock.elapsed()%6500)/6500
        glint=QLinearGradient(0,0,max(1,self.width()),0)
        center=.10+.80*phase
        for pos,alpha in [(0,0),(max(0,center-.10),0),(center,25),(min(1,center+.10),0),(1,0)]:
            glint.setColorAt(pos,QColor(225,210,210,alpha))
        p.fillRect(self.rect(),glint)
        p.setPen(QColor('#512727')); p.drawLine(0,self.height()-1,self.width(),self.height()-1)
