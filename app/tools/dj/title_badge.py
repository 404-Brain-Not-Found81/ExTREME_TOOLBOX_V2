"""Native sibling of the libmpv surfaces: metallic animated lower third."""
from PySide6.QtCore import Qt, QPoint, QRect
from PySide6.QtGui import (QBrush, QColor, QFont, QFontMetrics, QLinearGradient, QPainter,
                           QPen, QPolygon, QRegion)
from PySide6.QtWidgets import QWidget


class TitleBadge(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        # A non-native child would be covered by libmpv's native HWND.
        self.setAttribute(Qt.WidgetAttribute.WA_DontCreateNativeAncestors, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NativeWindow, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.text = ''
        self.frame = None
        self._screen = QRect()
        self._caption = ''
        self._font = QFont()
        self._reveal = 0
        self.hide()

    @staticmethod
    def _shape(w, h):
        c = min(16, max(3, h // 4))
        return QPolygon([QPoint(0, c), QPoint(c, 0), QPoint(w-1, 0),
                         QPoint(w-1, h-c-1), QPoint(w-c-1, h-1), QPoint(0, h-1)])

    def sync(self, text, frame, screen):
        if frame is None or not text:
            self.frame = None
            if not self.isHidden(): self.hide()
            return
        if screen.width() < 30 or screen.height() < 24:
            self.text, self.frame = text, frame
            self._screen = QRect()  # force layout when the screen grows again
            if not self.isHidden(): self.hide()
            return
        relayout = text != self.text or screen != self._screen or self.frame is None
        if not relayout and frame == self.frame:
            return
        self.text, self.frame = text, frame
        self._screen = QRect(screen)
        if relayout:
            self._layout(screen)
        reveal = max(0, min(self.width(), round(self.width() * frame[0])))
        if reveal == 0:
            if not self.isHidden(): self.hide()
            self._reveal = 0
            return
        if relayout or reveal != self._reveal:
            shape = QRegion(self._shape(self.width(), self.height()))
            self.setMask(shape.intersected(QRegion(0, 0, reveal, self.height())))
            self._reveal = reveal
        if self.isHidden():
            self.show()
            self.raise_()
        self.update()

    def _layout(self, screen):
        margin = max(3, min(22, round(screen.width() * .025)))
        max_w = max(1, screen.width() - 2*margin)
        h = min(max(20, round(screen.height() * .105)), 78, screen.height() - 2*margin)
        pad = max(6, h // 3)
        self._pad = pad
        font = QFont('Segoe UI'); font.setBold(True)
        font.setPixelSize(max(8, min(31, int(h*.47))))
        while font.pixelSize() > 8 and QFontMetrics(font).horizontalAdvance(self.text) > max_w-2*pad:
            font.setPixelSize(font.pixelSize()-1)
        fm = QFontMetrics(font)
        w = min(max_w, max(min(120, max_w), fm.horizontalAdvance(self.text)+2*pad))
        self._font = font
        self._caption = fm.elidedText(self.text, Qt.TextElideMode.ElideRight, max(1, w-2*pad))
        self.setGeometry(screen.x()+margin, screen.y()+screen.height()-margin-h, w, h)

    def paintEvent(self, event):
        if self.frame is None:
            return
        w, h = self.width(), self.height()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor('#120307'))
        # Chrome frame, deep ruby metal body and a luminous lower edge.
        border = QLinearGradient(0, 0, 0, h)
        for at, color in ((0., '#fff5e8'), (.18, '#8e777d'), (.44, '#2e2028'),
                          (.60, '#bda2a8'), (1., '#ff3157')):
            border.setColorAt(at, QColor(color))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(border))
        p.drawPolygon(self._shape(w, h))
        p.save(); p.translate(2, 2)
        body = QLinearGradient(0, 0, w*.32, h-4)
        for at, color in ((0., '#5b1027'), (.25, '#bb2044'), (.47, '#380712'),
                          (.75, '#17060e'), (1., '#680b23')):
            body.setColorAt(at, QColor(color))
        p.setBrush(QBrush(body)); p.drawPolygon(self._shape(w-4, h-4)); p.restore()
        p.fillRect(QRect(3, 4, max(1, w-6), 2), QColor('#ffa5ad'))
        p.fillRect(QRect(3, h-4, max(1, w-6), 2), QColor('#ff294c'))
        p.fillRect(QRect(4, h//4, max(2, h//12), max(1, h//2)), QColor('#ff4a64'))
        shine = self.frame[1]
        if shine >= 0:
            x = int((w+h)*shine)-h
            sweep = QLinearGradient(x-h*.5, 0, x+h*.5, 0)
            sweep.setColorAt(0., QColor(255,255,255,0))
            sweep.setColorAt(.5, QColor(255,216,221,125))
            sweep.setColorAt(1., QColor(255,255,255,0))
            p.fillRect(QRect(max(0, x-h), 2, min(w, 2*h), h-4), sweep)
        p.setFont(self._font)
        text_rect = QRect(self._pad, 0, max(1, w-2*self._pad), h)
        flags = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        p.setPen(QPen(QColor('#17040a'))); p.drawText(text_rect.translated(1, 1), flags, self._caption)
        p.setPen(QPen(QColor('#fff2ed'))); p.drawText(text_rect, flags, self._caption)
        p.end()
