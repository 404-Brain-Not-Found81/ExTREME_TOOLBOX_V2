"""Width-dependent plain-text painting without modifying the source strings."""
from math import ceil
from PySide6.QtCore import Qt, QSize, QRect, QRectF, QTimer
from PySide6.QtGui import QTextDocument, QTextOption, QAbstractTextDocumentLayout, QPalette, QFontMetrics, QColor, QLinearGradient
from PySide6.QtWidgets import QHeaderView, QStyledItemDelegate, QStyle, QStyleOptionViewItem, QStyleOptionHeader, QApplication


def document(text, font, width):
    doc = QTextDocument()
    doc.setDocumentMargin(0)
    doc.setDefaultFont(font)
    options = doc.defaultTextOption()
    options.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
    doc.setDefaultTextOption(options)
    doc.setPlainText(text)
    doc.setTextWidth(max(1, width))
    return doc


def paint_text(painter, doc, rect, palette, selected=False):
    painter.save()
    painter.setClipRect(rect)
    painter.translate(rect.topLeft())
    context = QAbstractTextDocumentLayout.PaintContext()
    context.palette = QPalette(palette)
    if selected:
        context.palette.setColor(QPalette.ColorRole.Text, palette.color(QPalette.ColorRole.HighlightedText))
    doc.documentLayout().draw(painter, context)
    painter.restore()


class WrappedHeader(QHeaderView):
    """Fit columns to the viewport; wrap header labels as well as cell values."""
    def __init__(self, view):
        super().__init__(Qt.Orientation.Horizontal, view)
        self.setMinimumSectionSize(36)
        self.setStretchLastSection(False)
        self.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._timer = QTimer(self); self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._fit_height)
        self.sectionResized.connect(self.schedule)
        self.sectionCountChanged.connect(self.schedule)

    def schedule(self, *_):
        self._timer.start(0)

    def _fit_height(self):
        if self.model() is None: return
        height = 32
        for i in range(self.count()):
            if self.isSectionHidden(i): continue
            text = self.model().headerData(i, self.orientation(), Qt.ItemDataRole.DisplayRole)
            if text is not None:
                height = max(height, ceil(document(str(text), self.font(), self.sectionSize(i)-12).size().height())+12)
        if height != self.height(): self.setFixedHeight(height)
        self.viewport().update()

    def paintSection(self, painter, rect, logicalIndex):
        if not rect.isValid(): return
        option = QStyleOptionHeader(); self.initStyleOption(option)
        self.initStyleOptionForIndex(option, logicalIndex)
        text = self.model().headerData(logicalIndex, self.orientation(), Qt.ItemDataRole.DisplayRole)
        text = "" if text is None else str(text); option.text = ''; option.rect = rect
        self.style().drawControl(QStyle.ControlElement.CE_Header, option, painter, self)
        area = rect.adjusted(6,6,-6,-6)
        doc = document(text, self.font(), area.width())
        paint_text(painter, doc, area, option.palette)


class WrappedDelegate(QStyledItemDelegate):
    def __init__(self, view, *, tree=False, copy_column=False):
        super().__init__(view); self.view = view; self.tree = tree; self.copy_column = copy_column

    def has_copy(self, index):
        return self.copy_column and index.column() == 0 and index.parent().isValid()

    def copy_rect(self, rect):
        return QRect(rect.right()-31, rect.top()+3, 29, 27)

    def _option(self, option, index):
        result = QStyleOptionViewItem(option); self.initStyleOption(result, index)
        value = index.data(Qt.ItemDataRole.DisplayRole)
        result.text = "" if value is None else str(value)
        return result

    def _width(self, index, option):
        width = self.view.columnWidth(index.column()) - 14
        if self.tree and index.column() == 0:
            depth = 1; parent = index.parent()
            while parent.isValid(): depth += 1; parent = parent.parent()
            width -= depth*self.view.indentation()
        if not option.icon.isNull(): width -= option.decorationSize.width()+6
        if self.has_copy(index): width -= 35
        return max(1, width)

    def sizeHint(self, option, index):
        opt = self._option(option, index)
        width = self._width(index, opt)
        metrics = QFontMetrics(opt.font)
        if not any(c in opt.text for c in ('\n','\r','\u2028','\u2029','\t')) and metrics.horizontalAdvance(opt.text) <= width:
            height = metrics.height()
        else:
            height = ceil(document(opt.text, opt.font, width).size().height())
        return QSize(self.view.columnWidth(index.column()), max(34, height+14))

    def paint(self, painter, option, index):
        opt = self._option(option, index); text = opt.text
        style = opt.widget.style() if opt.widget else QApplication.style()
        opt.text = ''
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget)
        area = opt.rect.adjusted(6,6,-6,-6)
        if not opt.icon.isNull(): area.adjust(opt.decorationSize.width()+6,0,0,0)
        if self.has_copy(index): area.adjust(0,0,-35,0)
        selected = bool(opt.state & QStyle.StateFlag.State_Selected)
        metrics = QFontMetrics(opt.font)
        if not any(c in text for c in ('\n','\r','\u2028','\u2029','\t')) and metrics.horizontalAdvance(text) <= area.width():
            painter.save(); painter.setClipRect(area); painter.setFont(opt.font)
            painter.setPen(opt.palette.color(QPalette.ColorRole.HighlightedText if selected else QPalette.ColorRole.Text))
            painter.drawText(area, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, text); painter.restore()
        else:
            doc = document(text, opt.font, area.width())
            paint_text(painter, doc, area, opt.palette, selected)
        if self.has_copy(index):
            from app.ui.widgets.icons import draw_icon
            button = self.copy_rect(opt.rect)
            gradient = QLinearGradient(0,button.top(),0,button.bottom())
            gradient.setColorAt(0,QColor('#353030')); gradient.setColorAt(.46,QColor('#1d1414'))
            gradient.setColorAt(.49,QColor('#0c0909')); gradient.setColorAt(1,QColor('#2A0101'))
            painter.save(); painter.fillRect(button,gradient); painter.setPen(QColor('#754343')); painter.drawRect(button.adjusted(0,0,-1,-1)); painter.restore()
            draw_icon(painter, 'copy', QRectF(button.adjusted(6,5,-6,-5)), '#f1eded')
