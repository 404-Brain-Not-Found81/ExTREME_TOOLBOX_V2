from PySide6.QtCore import Qt
from .metal_panel import MetalPanel


class DraggablePanel(MetalPanel):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.drag_origin=None

    def mousePressEvent(self,event):
        w=self.window()
        if event.button()==Qt.MouseButton.LeftButton and not (w.isFullScreen() or w.isMaximized()):
            if not (w.windowHandle() and w.windowHandle().startSystemMove()):
                self.drag_origin=event.globalPosition().toPoint()-w.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self,event):
        if self.drag_origin is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.window().move(event.globalPosition().toPoint()-self.drag_origin)

    def mouseReleaseEvent(self,event):
        self.drag_origin=None
        super().mouseReleaseEvent(event)
