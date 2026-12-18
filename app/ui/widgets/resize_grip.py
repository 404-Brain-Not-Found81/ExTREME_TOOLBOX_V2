from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget


class ResizeGrip(QWidget):
    def __init__(self, edges, cursor, parent=None):
        super().__init__(parent)
        self.edges = edges
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.setStyleSheet('background: #160303;')
        self.origin = None

    def mousePressEvent(self,event):
        w=self.window()
        if event.button()==Qt.MouseButton.LeftButton and not (w.isFullScreen() or w.isMaximized()):
            if w.windowHandle() and w.windowHandle().startSystemResize(self.edges):
                self.origin=None
            else:
                self.origin=event.globalPosition().toPoint(); self.initial=w.geometry()
            event.accept()

    def mouseMoveEvent(self,event):
        if self.origin is None or not event.buttons() & Qt.MouseButton.LeftButton: return
        w=self.window(); d=event.globalPosition().toPoint()-self.origin; g=self.initial; edges=self.edges
        left,top,right,bottom=g.left(),g.top(),g.right(),g.bottom()
        if edges & Qt.Edge.LeftEdge: left=min(right-w.minimumWidth()+1,left+d.x())
        if edges & Qt.Edge.RightEdge: right=max(left+w.minimumWidth()-1,right+d.x())
        if edges & Qt.Edge.TopEdge: top=min(bottom-w.minimumHeight()+1,top+d.y())
        if edges & Qt.Edge.BottomEdge: bottom=max(top+w.minimumHeight()-1,bottom+d.y())
        w.setGeometry(left,top,right-left+1,bottom-top+1)

    def mouseReleaseEvent(self,event):
        self.origin=None
        super().mouseReleaseEvent(event)
