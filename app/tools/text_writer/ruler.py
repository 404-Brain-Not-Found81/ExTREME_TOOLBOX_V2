"""A viewport-aligned horizontal ruler with a draggable paragraph indent."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPolygonF
from PySide6.QtWidgets import QMenu, QWidget

from .geometry import DPI, MARGIN, PAGE_WIDTH
from .paragraphs import LIST_INDENT, active_cursor, list_depth, max_ruler_offset, ruler_offset


class WritingRuler(QWidget):
    def __init__(self, editor, parent=None):
        super().__init__(parent)
        self.editor = editor
        self.setFixedHeight(35)
        self.setAccessibleName('LINEAL – Absatzeinzug')
        self.setToolTip('Klick oder Ziehen: Schreibposition · Rechtsklick: Einzug zurücksetzen')
        self.setCursor(Qt.CursorShape.SizeHorCursor)
        self._preview = None
        self._display = (0, 0)
        editor.item.format_changed.connect(self.sync)
        editor.geometry_changed.connect(self.update)
        editor.horizontalScrollBar().valueChanged.connect(lambda _: self.update())
        editor.horizontalScrollBar().rangeChanged.connect(lambda *_: self.update())
        editor.verticalScrollBar().rangeChanged.connect(lambda *_: self.update())
        self.sync()

    def sync(self):
        cursor = active_cursor(self.editor.item.textCursor())
        state = (ruler_offset(cursor), list_depth(cursor))
        if state != self._display:
            self._display = state
            self.update()

    def _paper_x(self):
        # Sibling coordinates via global mapping include viewport border and
        # scrollbar offsets even when the paper is centered in a wider view.
        vp = self.editor.viewport()
        origin = vp.mapToGlobal(self.editor.mapFromScene(QPointF(0, 0)))
        return self.mapFromGlobal(origin).x()

    def _base(self):
        return MARGIN + self._display[1] * LIST_INDENT

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor('#241919'))
        origin = self._paper_x()
        p.fillRect(QRectF(origin, 0, PAGE_WIDTH, self.height()), QColor('#c9b9b9'))
        p.fillRect(QRectF(origin + MARGIN, 0, PAGE_WIDTH - 2 * MARGIN, self.height()), QColor('#f3eaea'))
        p.setPen(QColor('#5b4444'))
        font = QFont(self.font())
        font.setPixelSize(10)
        p.setFont(font)
        # Half-centimeter ticks; labels in centimeters from the writing margin.
        cm = DPI / 2.54
        for half in range(int((PAGE_WIDTH - 2 * MARGIN) / (cm / 2)) + 1):
            x = origin + MARGIN + half * cm / 2
            if x < 0 or x > self.width():
                continue
            major = half % 2 == 0
            p.drawLine(QPointF(x, 20 if major else 24), QPointF(x, 30))
            if major:
                p.drawText(QRectF(x - 12, 1, 24, 16), Qt.AlignmentFlag.AlignCenter, str(half // 2))
        offset = self._display[0] if self._preview is None else self._preview
        x = origin + self._base() + offset
        p.setBrush(QColor('#871700'))
        p.setPen(QColor('#3e1111'))
        p.drawPolygon(QPolygonF([QPointF(x - 6, 18), QPointF(x + 6, 18), QPointF(x + 6, 23),
                                 QPointF(x, 31), QPointF(x - 6, 23)]))
        p.end()

    def _offset_at(self, x):
        return max(0, min(x - self._paper_x() - self._base(), max_ruler_offset(self._display[1])))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._preview = self._offset_at(event.position().x())
            self.update()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._preview is not None and event.buttons() & Qt.MouseButton.LeftButton:
            offset = self._offset_at(event.position().x())
            if offset != self._preview:
                self._preview = offset
                self.update()
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._preview is not None:
            offset = self._offset_at(event.position().x())
            self._preview = None
            # Commit once per drag rather than relayout the document for each pixel.
            self.editor.focus_editor()
            self.editor.item.indent(offset)
            self.update()
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        reset = menu.addAction('Einzug zurücksetzen')
        if menu.exec(event.globalPos()) == reset:
            self.editor.focus_editor()
            self.editor.item.indent(0)
        event.accept()
