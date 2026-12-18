"""Paragraph/list formatting; Qt owns document, list membership and undo."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF, QTextBlockFormat, QTextCursor, QTextFormat, QTextListFormat
from PySide6.QtWidgets import QApplication

from .geometry import MARGIN, PAGE_WIDTH

ALIGNMENTS = (
    ('left', 'Linksbündig', Qt.AlignmentFlag.AlignLeft),
    ('center', 'Mittig', Qt.AlignmentFlag.AlignHCenter),
    ('right', 'Rechtsbündig', Qt.AlignmentFlag.AlignRight),
    ('justify', 'Blocksatz', Qt.AlignmentFlag.AlignJustify),
)
STYLE = QTextListFormat.Style
LIST_STYLES = (
    ('decimal', '1, 2, 3 …', STYLE.ListDecimal),
    ('dash', '-', STYLE.ListStyleUndefined),
    ('plus', '+', STYLE.ListStyleUndefined),
    ('circle', 'o', STYLE.ListStyleUndefined),
    ('roman', 'I, II, III …', STYLE.ListUpperRoman),
    ('upper', 'A, B, C …', STYLE.ListUpperAlpha),
    ('lower', 'a, b, c …', STYLE.ListLowerAlpha),
)
# Qt has no literal -, + or o list styles. A native list with an undefined
# marker and this format property keeps membership/undo independent of painting.
MARKER_PROPERTY = QTextFormat.Property.UserProperty.value + 1
MARKERS = {'dash': '-', 'plus': '+', 'circle': 'o'}
LIST_INDENT = 28
MIN_TEXT_WIDTH = 64


def active_cursor(cursor):
    """Use the selected paragraph, not a trailing unselected block boundary."""
    result = QTextCursor(cursor)
    if (result.hasSelection() and result.position() == result.selectionEnd() and
            result.positionInBlock() == 0):
        result.setPosition(result.position() - 1)
    return result


def alignment_key(cursor):
    flags = active_cursor(cursor).blockFormat().alignment()
    return next((key for key, _, flag in ALIGNMENTS if flags & flag), 'left')


def list_key(text_list):
    if text_list is None:
        return None
    fmt = text_list.format()
    if fmt.style() == STYLE.ListStyleUndefined:
        key = fmt.property(MARKER_PROPERTY)
        return key if key in MARKERS else None
    return next((key for key, _, style in LIST_STYLES if fmt.style() == style), None)


def list_format(key, depth, previous=None):
    fmt = QTextListFormat(previous) if previous is not None else QTextListFormat()
    fmt.setStyle(next(style for name, _, style in LIST_STYLES if name == key))
    fmt.setIndent(depth)
    if key in MARKERS:
        fmt.setProperty(MARKER_PROPERTY, key)
    else:
        fmt.clearProperty(MARKER_PROPERTY)
    return fmt


def list_depth(cursor):
    current = cursor.currentList()
    return current.format().indent() if current is not None else 0


def paragraph_selection(cursor):
    """Normalize a selection to its affected blocks, excluding a bare end boundary."""
    result = QTextCursor(cursor)
    if cursor.hasSelection():
        doc = cursor.document()
        first = doc.findBlock(cursor.selectionStart())
        last = doc.findBlock(cursor.selectionEnd() - 1)
        result.setPosition(first.position())
        result.setPosition(last.position() + last.length() - 1, QTextCursor.MoveMode.KeepAnchor)
    return result


def max_ruler_offset(depth=0):
    return max(0, PAGE_WIDTH - 2 * MARGIN - depth * LIST_INDENT - MIN_TEXT_WIDTH)


def ruler_offset(cursor):
    return max(0, cursor.blockFormat().leftMargin())


def set_alignment(cursor, key):
    fmt = QTextBlockFormat()
    fmt.setAlignment(next(flag for name, _, flag in ALIGNMENTS if key == name))
    paragraph_selection(cursor).mergeBlockFormat(fmt)


def set_ruler_offset(cursor, offset):
    # Clamp independently per selected paragraph: mixed list levels must not
    # produce a zero/negative remaining line width.
    work = paragraph_selection(cursor)
    doc = cursor.document()
    first = doc.findBlock(work.selectionStart())
    end = work.selectionEnd()
    work.beginEditBlock()
    try:
        block = first
        while block.isValid() and block.position() <= end:
            part = QTextCursor(block)
            value = max(0, min(offset, max_ruler_offset(list_depth(part))))
            fmt = QTextBlockFormat()
            fmt.setLeftMargin(value)
            if value:
                fmt.setAlignment(Qt.AlignmentFlag.AlignLeft)
            part.mergeBlockFormat(fmt)
            block = block.next()
    finally:
        work.endEditBlock()


def start_list(cursor, key):
    """Create a list or a child list; retain the parent item at a nonempty caret."""
    work = paragraph_selection(cursor)
    depth = list_depth(active_cursor(cursor)) + 1
    if max_ruler_offset(depth - 1) < LIST_INDENT:
        return cursor
    work.beginEditBlock()
    try:
        if cursor.currentList() is not None and not cursor.hasSelection() and cursor.block().length() > 1:
            # Split at the caret so an existing parent entry is not discarded.
            # At the beginning of an entry, nest that entry instead of making
            # an empty parent line.
            if cursor.positionInBlock() > 0:
                work.insertBlock()
        # A new level may require a smaller ruler indent to leave writing space.
        first = work.document().findBlock(work.selectionStart())
        end = work.selectionEnd()
        work.createList(list_format(key, depth))
        block = first
        while block.isValid() and block.position() <= end:
            part = QTextCursor(block)
            limit = max_ruler_offset(list_depth(part))
            if ruler_offset(part) > limit:
                fmt = QTextBlockFormat()
                fmt.setLeftMargin(limit)
                part.mergeBlockFormat(fmt)
            block = block.next()
    finally:
        work.endEditBlock()
    return cursor if cursor.hasSelection() else work


def change_list_style(cursor, key):
    current = active_cursor(cursor).currentList()
    if current is not None:
        old = current.format()
        current.setFormat(list_format(key, old.indent(), old))


def end_list(cursor):
    """Remove list membership from the affected paragraphs, retaining their text."""
    work = paragraph_selection(cursor)
    doc = cursor.document()
    first = doc.findBlock(work.selectionStart())
    end = work.selectionEnd()
    work.beginEditBlock()
    try:
        block = first
        while block.isValid() and block.position() <= end:
            current = block.textList()
            if current is not None:
                current.remove(block)
                # Qt's remove() may convert list indent to paragraph indent.
                part = QTextCursor(block)
                fmt = QTextBlockFormat()
                fmt.setIndent(0)
                part.mergeBlockFormat(fmt)
            block = block.next()
    finally:
        work.endEditBlock()


def finish_list(cursor):
    """Leave the list at the caret without stripping the preceding entry."""
    work = active_cursor(cursor)
    work.clearSelection()
    if work.currentList() is None:
        return work
    work.beginEditBlock()
    try:
        if work.positionInBlock() > 0:
            work.insertBlock()
        end_list(work)
    finally:
        work.endEditBlock()
    return work


def paint_custom_markers(item, painter, exposed):
    """Draw only exposed custom markers, without a document-wide Python scan."""
    if exposed.isEmpty():
        return
    doc = item.document()
    layout = doc.documentLayout()
    pos = layout.hitTest(QPointF(MARGIN, exposed.top()), Qt.HitTestAccuracy.FuzzyHit)
    block = doc.findBlock(max(0, pos))
    # Fuzzy hit can resolve to the next paragraph in a gap.
    if block.previous().isValid():
        block = block.previous()
    selection = item.textCursor()
    palette = QApplication.palette()
    painter.save()
    while block.isValid():
        rect = layout.blockBoundingRect(block)
        if rect.top() > exposed.bottom():
            break
        marker = MARKERS.get(list_key(block.textList()))
        if marker and rect.bottom() >= exposed.top():
            text_layout = block.layout()
            if text_layout.lineCount():
                line = text_layout.lineAt(0)
                font = block.charFormat().font().resolve(doc.defaultFont())
                metrics = QFontMetricsF(font)
                # Qt uses the first line's actual text edge for list markers.
                edge = line.naturalTextRect()
                if block.textDirection() == Qt.LayoutDirection.RightToLeft:
                    x = rect.left() + edge.right() + metrics.horizontalAdvance(' ')
                else:
                    x = rect.left() + edge.left() - metrics.horizontalAdvance(' ' + marker)
                y = rect.top() + line.y() + line.ascent()
                painter.setFont(font)
                selected = (selection.hasSelection() and
                            selection.selectionStart() < block.position() < selection.selectionEnd())
                if selected:
                    painter.fillRect(QRectF(x, y - metrics.ascent(), metrics.horizontalAdvance(marker), metrics.height()), palette.highlight())
                    painter.setPen(palette.highlightedText().color())
                else:
                    painter.setPen(QColor('#171313'))
                painter.drawText(QPointF(x, y), marker)
        block = block.next()
    painter.restore()
