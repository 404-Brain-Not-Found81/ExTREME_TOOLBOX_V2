"""Shared, aspect-correct DJ screen with stable native output windows."""
from PySide6.QtCore import Qt, QRect
from PySide6.QtGui import QPainter, QPixmap, QColor
from PySide6.QtWidgets import QWidget, QSizePolicy
from app.config import LOGOS
from .video_geometry import screen_geometry
from .title_badge import TitleBadge


class VideoPanel(QWidget):
    MUSIC_SURFACE = 2

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(130, 90)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.logo = QPixmap(str(LOGOS / 'Logo_3.webp'))
        self.music_image = QPixmap(str(LOGOS / 'Dancing_Queen.webp'))
        self.surfaces = []
        self.current = None
        self.picture = 'idle'
        self.fullscreen = False
        for _ in range(3):
            surface = QWidget(self)
            surface.setAttribute(Qt.WidgetAttribute.WA_DontCreateNativeAncestors, True)
            surface.setAttribute(Qt.WidgetAttribute.WA_NativeWindow, True)
            surface.setStyleSheet('background: #000000;')
            surface.hide()
            self.surfaces.append(surface)
        self.badge = TitleBadge(self)

    def handle(self, index):
        surface = self.surfaces[index]
        surface.setGeometry(self.screen_rect())
        return int(surface.winId()) & 0xffffffff

    def screen_rect(self):
        return QRect(*screen_geometry(self.width(), self.height(), centered=self.fullscreen))

    def show_title(self, text, frame):
        self.badge.sync(text, frame, self.screen_rect())

    def _relayout_badge(self):
        self.show_title(self.badge.text, self.badge.frame)

    def set_fullscreen(self, enabled):
        if self.fullscreen == enabled:
            return
        self.fullscreen = enabled
        if self.current is not None:
            self.surfaces[self.current].setGeometry(self.screen_rect())
        self._relayout_badge()
        if not self.badge.isHidden(): self.badge.raise_()
        self.update()

    def show_deck(self, index, picture='idle'):
        if index is not None:
            picture = None
        if (index, picture) == (self.current, self.picture):
            return
        if index != self.current:
            if self.current is not None:
                self.surfaces[self.current].hide()
            self.current = index
            if index is not None:
                surface = self.surfaces[index]
                surface.setGeometry(self.screen_rect())
                surface.show()
                surface.raise_()
                if not self.badge.isHidden(): self.badge.raise_()
        self.picture = picture
        self.update()

    def resizeEvent(self, event):
        if self.current is not None:
            self.surfaces[self.current].setGeometry(self.screen_rect())
        if hasattr(self, "badge"): self._relayout_badge()
        super().resizeEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor('#000000' if self.fullscreen else '#100909'))
        rect = self.screen_rect()
        p.fillRect(rect, QColor('#000000'))
        if self.current is None and self.picture in ('idle', 'music'):
            self._draw_picture(p, rect, self.music_image if self.picture == 'music' else self.logo)
        p.end()

    @staticmethod
    def _draw_picture(painter, rect, pixmap):
        if pixmap.isNull() or rect.isEmpty(): return
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        size = pixmap.size().scaled(rect.size(), Qt.AspectRatioMode.KeepAspectRatio)
        target = QRect(rect.x()+(rect.width()-size.width())//2,
                       rect.y()+(rect.height()-size.height())//2,
                       size.width(), size.height())
        painter.drawPixmap(target, pixmap)
