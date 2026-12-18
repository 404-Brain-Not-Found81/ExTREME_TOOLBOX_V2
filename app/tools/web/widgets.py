"""Shared native tool chrome using the Toolbox's metallic design language."""
from PySide6.QtCore import Qt, QRectF, QRect, QSize
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QLabel, QHBoxLayout, QApplication, QMessageBox, QWidget, QHeaderView, QAbstractItemView, QLayout, QVBoxLayout
from app.ui.widgets.metal_button import MetalButton
from app.ui.widgets.icons import draw_icon
from app.config import LOGOS

from app.ui.styles import NATIVE_TOOL_STYLESHEET


def label(text=''):
    w = QLabel(text); w.setTextFormat(Qt.TextFormat.PlainText); w.setWordWrap(True); return w


def status_label(text=''):
    w = label(text); w.setObjectName('nativeStatus'); return w


def vector_icon(name, size=24):
    pix = QPixmap(size,size); pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix); painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    draw_icon(painter,name,QRectF(1,1,size-2,size-2),'#e6baba'); painter.end()
    return QIcon(pix)


def button(text, callback):
    t = text.lower()
    icon = next((name for words,name in [ (('löschen','entfernen'),'trash'),(('alle öffnen',),'expand'),(('alle schließen',),'collapse'),(('import','öffnen','csv'),'upload'),(('export','speichern','kopieren'),'save'),(('ordner',),'folder'),(('umbenennen',),'rename'),(('verschieben',),'move'),(('schließen','abbrechen'),'close'),(('berechnen','rechenschritt'),'calculator'),(('zurücksetzen',),'restore'),(('zurück','erste','oben'),'collapse'),(('weiter','letzte','unten'),'expand'),(('übernehmen',),'check'),(('hinzufügen',),'prompt'),(('suchen','spalten','datensatz'),'table')] if any(word in t for word in words)), 'text')
    w = MetalButton(text, icon); w.setMinimumWidth(w.fontMetrics().horizontalAdvance(text)+48); w.clicked.connect(lambda: callback()); return w


class ToolbarLayout(QLayout):
    """Width-aware native action row; labels remain visible on small windows."""
    def __init__(self):
        super().__init__(); self.items = []; self.setContentsMargins(0,0,0,0); self.setSpacing(6)

    def addItem(self,item): self.items.append(item)
    def count(self): return len(self.items)
    def itemAt(self,index): return self.items[index] if 0 <= index < len(self.items) else None
    def takeAt(self,index): return self.items.pop(index) if 0 <= index < len(self.items) else None
    def expandingDirections(self): return Qt.Orientation(0)
    def hasHeightForWidth(self): return True
    def heightForWidth(self,width): return self._arrange(QRect(0,0,width,0),False)
    def minimumSize(self):
        size=QSize(0,0)
        for item in self.items: size=size.expandedTo(item.minimumSize())
        return size
    def sizeHint(self): return self.minimumSize()
    def setGeometry(self,rect):
        super().setGeometry(rect); self._arrange(rect,True)
    def _arrange(self,rect,apply):
        x,y=rect.x(),rect.y(); height=0; spacing=self.spacing()
        for item in self.items:
            if item.isEmpty(): continue
            size=item.sizeHint().expandedTo(item.minimumSize())
            width=min(size.width(),max(item.minimumSize().width(),rect.width()))
            if x>rect.x() and x+width>rect.x()+rect.width():
                x=rect.x(); y+=height+spacing; height=0
            if apply: item.setGeometry(QRect(x,y,width,size.height()))
            x+=width+spacing; height=max(height,size.height())
        return y-rect.y()+height


def bar(layout, *items):
    row = ToolbarLayout()
    for item in items: row.addWidget(item)
    layout.addLayout(row)
    return row


def style_view(view):
    view.setAlternatingRowColors(True); view.setIconSize(QSize(20,20))
    view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    header = view.header() if hasattr(view,'header') else view.horizontalHeader()
    header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    header.setDefaultSectionSize(220); header.setStretchLastSection(True)


def copy(text):
    QApplication.clipboard().setText(text)


def error(owner, exc):
    QMessageBox.warning(owner, 'Fehler', str(exc))


class NativePage(QWidget):
    def __init__(self):
        super().__init__(); self.setObjectName('nativeTool'); self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground); self.setStyleSheet(NATIVE_TOOL_STYLESHEET)
        self.setWindowIcon(QIcon(str(LOGOS/'Logo_2.ico')))

    def heading(self, layout, title, subtitle, icon, action=None):
        layout.setContentsMargins(14,12,14,12); layout.setSpacing(9)
        panel=QWidget(); panel.setObjectName('nativeHeader'); row=QHBoxLayout(panel); row.setContentsMargins(14,10,14,10)
        mark=QLabel(); mark.setPixmap(vector_icon(icon,42).pixmap(42,42)); row.addWidget(mark)
        column=QVBoxLayout(); column.setSpacing(2); heading=label(title); heading.setObjectName('nativeTitle'); column.addWidget(heading)
        detail=label(subtitle); detail.setObjectName('nativeSubtitle'); column.addWidget(detail); row.addLayout(column,1)
        if action is not None: row.addWidget(action)
        layout.addWidget(panel)

    def stop_tasks(self):
        """All operations are synchronous; no background tasks to stop."""
        pass
