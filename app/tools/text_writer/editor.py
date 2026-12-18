"""One editable Qt document, with real line pagination and separate paper painting."""
from PySide6.QtCore import QRectF, QSizeF, Qt, Signal
from PySide6.QtGui import (QColor, QFontDatabase, QPainter, QTextCursor,
                           QTextOption)
from PySide6.QtWidgets import (QGraphicsItem, QGraphicsScene, QGraphicsTextItem,
                               QGraphicsView, QStyle, QStyleOptionGraphicsItem)

from .paragraphs import (change_list_style, end_list, finish_list, paint_custom_markers, ruler_offset,
                         set_alignment, set_ruler_offset, start_list, LIST_INDENT)
from .geometry import (DEFAULT_FONT_SIZE, GAP, MARGIN, OUTER, PAGE_HEIGHT,
                       PAGE_WIDTH, STRIDE, pages_for_height, paper_top, visible_pages)


class WritingItem(QGraphicsTextItem):
    format_changed = Signal()

    def __init__(self):
        super().__init__()
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextEditorInteraction)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemUsesExtendedStyleOption)
        self.setCacheMode(QGraphicsItem.CacheMode.NoCache)
        self.setDefaultTextColor(QColor('#171313'))
        doc = self.document()
        font = QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont)
        font.setPixelSize(DEFAULT_FONT_SIZE)
        doc.setDefaultFont(font)
        doc.setUndoRedoEnabled(False)
        doc.setDocumentMargin(0)
        doc.setIndentWidth(LIST_INDENT)
        self._return_pending = False
        frame = doc.rootFrame()
        fmt = frame.frameFormat()
        fmt.setLeftMargin(MARGIN)
        fmt.setRightMargin(MARGIN)
        # Half a visual gap on each side of the native page slot. The remaining
        # margins are inside the white paper and repeat at each native break.
        fmt.setTopMargin(MARGIN + GAP / 2)
        fmt.setBottomMargin(MARGIN + GAP / 2)
        frame.setFrameFormat(fmt)
        option = doc.defaultTextOption()
        option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        option.setAlignment(Qt.AlignmentFlag.AlignLeft)
        doc.setDefaultTextOption(option)
        doc.setPageSize(QSizeF(PAGE_WIDTH, STRIDE))
        doc.setUndoRedoEnabled(True)
        doc.setModified(False)

    def paint(self, painter, option, widget=None):
        # Keep the native caret/selection but suppress the graphics-item outline.
        clean = QStyleOptionGraphicsItem(option)
        clean.state &= ~(QStyle.StateFlag.State_HasFocus | QStyle.StateFlag.State_Selected)
        super().paint(painter, clean, widget)
        paint_custom_markers(self, painter, clean.exposedRect)

    def merge_format(self, fmt):
        self._return_pending = False
        cursor = self.textCursor()
        cursor.mergeCharFormat(fmt)
        self.setTextCursor(cursor)
        self.format_changed.emit()

    def _paragraph_action(self, operation, *args):
        self._return_pending = False
        cursor = self.textCursor()
        result = operation(cursor, *args)
        self.setTextCursor(result if isinstance(result, QTextCursor) else cursor)
        self.format_changed.emit()

    def align(self, key):
        self._paragraph_action(set_alignment, key)

    def create_list(self, key):
        self._paragraph_action(start_list, key)

    def select_list_style(self, key):
        self._paragraph_action(change_list_style, key)

    def stop_list(self):
        self._paragraph_action(finish_list)

    def indent(self, offset):
        self._paragraph_action(set_ruler_offset, offset)

    def keyPressEvent(self, event):
        cursor = self.textCursor()
        plain_return = (event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and
                        not event.modifiers() & (Qt.KeyboardModifier.ShiftModifier |
                                                 Qt.KeyboardModifier.ControlModifier |
                                                 Qt.KeyboardModifier.AltModifier |
                                                 Qt.KeyboardModifier.MetaModifier))
        active = cursor.currentList() is not None or ruler_offset(cursor) > 0
        if plain_return and active:
            if self._return_pending and not event.isAutoRepeat():
                # Second Return ends both active modes at the new paragraph;
                # earlier paragraphs and their list membership stay intact.
                cursor.beginEditBlock()
                try:
                    if cursor.currentList() is not None:
                        end_list(cursor)
                    if ruler_offset(cursor):
                        set_ruler_offset(cursor, 0)
                finally:
                    cursor.endEditBlock()
                self.setTextCursor(cursor)
                self._return_pending = False
            else:
                # Native Qt otherwise exits a list on its first empty Return.
                # Keep the new paragraph in the same list until double Return.
                if cursor.currentList() is not None and cursor.block().length() == 1:
                    cursor.insertBlock()
                    self.setTextCursor(cursor)
                else:
                    super().keyPressEvent(event)
                self._return_pending = not event.isAutoRepeat()
            event.accept()
        else:
            self._return_pending = False
            super().keyPressEvent(event)
        self.format_changed.emit()

    def mousePressEvent(self, event):
        self._return_pending = False
        super().mousePressEvent(event)
        self.format_changed.emit()

    def mouseMoveEvent(self, event):
        selecting = bool(event.buttons() & Qt.MouseButton.LeftButton)
        before = self.textCursor() if selecting else None
        super().mouseMoveEvent(event)
        if selecting:
            after = self.textCursor()
            if before.position() != after.position() or before.anchor() != after.anchor():
                self.format_changed.emit()

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        self.format_changed.emit()

    def mouseDoubleClickEvent(self, event):
        self._return_pending = False
        super().mouseDoubleClickEvent(event)
        self.format_changed.emit()

    def inputMethodEvent(self, event):
        self._return_pending = False
        super().inputMethodEvent(event)
        self.format_changed.emit()

    def contextMenuEvent(self, event):
        self._return_pending = False
        super().contextMenuEvent(event)
        self.format_changed.emit()


class PagedEditor(QGraphicsView):
    """Paint only visible A4 sheets; Qt owns text, cursor and undo history."""
    geometry_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('writerEditor')
        self.setAccessibleName('TEXT WRITER – A4-Texteditor')
        self.setStyleSheet('QGraphicsView#writerEditor { background:#171111; border:1px solid #553030; }')
        self.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self.setCacheMode(QGraphicsView.CacheModeFlag.CacheNone)
        self.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.MinimalViewportUpdate)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._scene = QGraphicsScene(self)
        self._scene.setItemIndexMethod(QGraphicsScene.ItemIndexMethod.NoIndex)
        self.setScene(self._scene)
        self.item = WritingItem()
        self._scene.addItem(self.item)
        self._pages = 0
        layout = self.item.document().documentLayout()
        layout.documentSizeChanged.connect(self._size_changed)
        layout.pageCountChanged.connect(self._set_pages)
        self._set_pages(self.item.document().pageCount())
        self._scene.setFocusItem(self.item)

    def _size_changed(self, size):
        self._set_pages(pages_for_height(size.height()))

    def _set_pages(self, count):
        count = max(1, count)
        if count == self._pages:
            return
        self._pages = count
        self._scene.setSceneRect(-OUTER, 0, PAGE_WIDTH + 2 * OUTER, count * STRIDE)
        self.viewport().update()

    def drawBackground(self, painter, rect):
        painter.fillRect(rect, QColor('#171111'))
        painter.save()
        painter.setPen(QColor('#9f8b8b'))
        painter.setBrush(QColor('#ffffff'))
        for page in visible_pages(rect.top(), rect.bottom(), self._pages):
            paper = QRectF(0, paper_top(page), PAGE_WIDTH, PAGE_HEIGHT)
            painter.drawRect(paper)
        painter.restore()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.geometry_changed.emit()

    def focus_editor(self):
        self.setFocus(Qt.FocusReason.OtherFocusReason)
        self.item.setFocus(Qt.FocusReason.OtherFocusReason)

    def mousePressEvent(self, event):
        pos = self.mapToScene(event.position().toPoint())
        # Clicking below the last laid-out line on the final sheet must still
        # place a usable caret at the end, even outside the text item's bounds.
        if (event.button() == Qt.MouseButton.LeftButton and
                0 <= pos.x() <= PAGE_WIDTH and 0 <= pos.y() < self._pages * STRIDE and
                not self.item.contains(self.item.mapFromScene(pos))):
            self.focus_editor()
            cursor = self.item.textCursor()
            mode = (QTextCursor.MoveMode.KeepAnchor if event.modifiers() & Qt.KeyboardModifier.ShiftModifier
                    else QTextCursor.MoveMode.MoveAnchor)
            cursor.movePosition(QTextCursor.MoveOperation.End, mode)
            self.item._return_pending = False
            self.item.setTextCursor(cursor)
            self.item.format_changed.emit()
            event.accept()
            return
        super().mousePressEvent(event)
