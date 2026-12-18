"""Square, metallic status badge painted inside a tool button."""
from PySide6.QtCore import Qt, QRect, QRectF
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPen


def badge_rect(width):
    return QRect(width - 110, 6, 104, 22)


def paint_tool_badge(painter, rect, text, phase):
    painter.save()
    r = QRectF(rect).adjusted(.5, .5, -.5, -.5)
    if text == 'NEW':
        colors = ('#57a67c', '#205d3b', '#123724', '#194b32')
        border, foreground = '#93e4ad', '#f1fff5'
    else:
        colors = ('#a88a4d', '#74551f', '#3b2b13', '#654619')
        border, foreground = '#d5b875', '#fff1cf'
    base = QLinearGradient(r.topLeft(), r.bottomLeft())
    for pos, color in zip((0, .45, .49, 1), colors):
        base.setColorAt(pos, QColor(color))
    painter.fillRect(r, base)
    # The highlight moves within the badge only, leaving the button body grey when disabled.
    glint = QLinearGradient(r.left(), r.top(), r.right(), r.bottom())
    center = .14 + .72 * phase
    for pos, alpha in ((0, 0), (center-.14, 0), (center, 72), (center+.14, 0), (1, 0)):
        glint.setColorAt(pos, QColor(255, 255, 255, alpha))
    painter.fillRect(r, glint)
    painter.setPen(QPen(QColor(border), 1)); painter.drawRect(r)
    font = QFont(painter.font()); font.setPixelSize(11); font.setBold(True)
    painter.setFont(font); painter.setPen(QColor(foreground))
    painter.drawText(r, Qt.AlignmentFlag.AlignCenter, text)
    painter.restore()
