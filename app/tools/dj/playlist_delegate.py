"""Paint only visible playlist rows; no per-track widgets or text-width layout."""
from PySide6.QtCore import Qt, QRect, QSize, QPointF
from PySide6.QtGui import QColor, QFont, QFontMetrics, QLinearGradient
from PySide6.QtWidgets import QStyledItemDelegate, QStyle

ROLE = Qt.ItemDataRole.UserRole
STATUS_ROLE = int(ROLE) + 1
LABELS = {'waiting': 'WARTET', 'loading': 'LÄDT', 'ready': 'BEREIT',
          'playing': 'SPIELT', 'paused': 'PAUSE', 'played': 'GESPIELT', 'error': 'FEHLER'}
COLORS = {'playing': '#9ce7ad', 'ready': '#f5cb88', 'error': '#ff9696',
          'played': '#ad9999', 'loading': '#edb9a2', 'paused': '#f5cb88'}


def row_geometry(width, height, digits):
    """Return number and text columns relative to a row, even at narrow widths."""
    gutter = min(max(34, 13 + digits * 8), max(1, width // 3))
    return (5, 5, max(0, gutter - 7), max(0, height - 10)), (gutter + 6, 5, max(0, width - gutter - 12), max(0, height - 10))


class PlaylistDelegate(QStyledItemDelegate):
    def sizeHint(self, option, index):
        # A long filename must never determine the list's minimum width.
        return QSize(1, max(48, 2 * option.fontMetrics.height() + 16))

    def paint(self, painter, option, index):
        rect = option.rect
        if rect.isEmpty(): return
        painter.save()
        painter.setClipRect(rect)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hover = bool(option.state & QStyle.StateFlag.State_MouseOver)
        status, deck = index.data(STATUS_ROLE) or ('waiting', '')
        top, bottom = (('#743333', '#350707') if selected else
                       ('#453131', '#211010') if hover else
                       ('#362b2b', '#180b0b') if index.row() % 2 == 0 else ('#292020', '#130909'))
        background = QLinearGradient(QPointF(rect.topLeft()), QPointF(rect.bottomLeft()))
        background.setColorAt(0, QColor(top)); background.setColorAt(.48, QColor(bottom))
        background.setColorAt(.52, QColor(bottom)); background.setColorAt(1, QColor('#2A0101'))
        painter.fillRect(rect, background)
        accent = QColor(COLORS.get(status, '#8e5555'))
        painter.fillRect(QRect(rect.x(), rect.y(), 3, rect.height()), accent)
        painter.setPen(QColor('#db7373' if selected else '#573737'))
        painter.drawRect(rect.adjusted(0, 0, -1, -1))
        number = f'{index.row()+1:02d}'
        digits = max(2, len(str(index.model().rowCount())))
        number_box, text_box = row_geometry(rect.width(), rect.height(), digits)
        nr = QRect(*number_box).translated(rect.topLeft())
        tx = QRect(*text_box).translated(rect.topLeft())
        if nr.width() > 0:
            metal = QLinearGradient(QPointF(nr.topLeft()), QPointF(nr.bottomLeft()))
            metal.setColorAt(0, QColor('#655454')); metal.setColorAt(.48, QColor('#332626'))
            metal.setColorAt(.52, QColor('#1b1212')); metal.setColorAt(1, QColor('#392020'))
            painter.fillRect(nr, metal); painter.setPen(QColor('#976969')); painter.drawRect(nr.adjusted(0,0,-1,-1))
            font = QFont(option.font); font.setBold(True)
            painter.setFont(font); painter.setPen(QColor('#fff1e8'))
            painter.drawText(nr, Qt.AlignmentFlag.AlignCenter, QFontMetrics(font).elidedText(number, Qt.TextElideMode.ElideRight, max(0, nr.width()-4)))
        if tx.width() > 0:
            name = str(index.data(Qt.ItemDataRole.DisplayRole) or '')
            font = QFont(option.font); font.setBold(True); painter.setFont(font)
            metrics = QFontMetrics(font)
            first = QRect(tx.x(), tx.y(), tx.width(), tx.height() // 2)
            second = QRect(tx.x(), first.bottom()+1, tx.width(), tx.height()-first.height())
            align = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter) | int(Qt.TextFlag.TextSingleLine)
            painter.setPen(QColor('#fff1ed' if status != 'played' else '#d3baba'))
            painter.drawText(first, int(align), metrics.elidedText(name, Qt.TextElideMode.ElideRight, first.width()))
            font.setBold(False); painter.setFont(font); painter.setPen(accent)
            detail = (f'DECK {deck}  ·  ' if deck else '') + LABELS.get(status, status)
            painter.drawText(second, int(align), QFontMetrics(font).elidedText(detail, Qt.TextElideMode.ElideRight, second.width()))
        painter.restore()
