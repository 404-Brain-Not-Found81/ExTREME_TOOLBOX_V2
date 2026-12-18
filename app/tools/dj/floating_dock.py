"""Dock lifecycles: closing a floating tool returns it to the workspace."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDockWidget


class FloatingDock(QDockWidget):
    def __init__(self, title, parent):
        super().__init__(title, parent)
        self._closing = False
        self.setAllowedAreas(Qt.DockWidgetArea.RightDockWidgetArea | Qt.DockWidgetArea.BottomDockWidgetArea)
        self.setFeatures(QDockWidget.DockWidgetFeature.DockWidgetMovable |
                         QDockWidget.DockWidgetFeature.DockWidgetFloatable)

    def toggle_floating(self):
        if not self._closing:
            self.setFloating(not self.isFloating())

    def closeEvent(self, event):
        if self._closing:
            super().closeEvent(event)
        else:
            event.ignore()
            if self.isFloating():
                self.setFloating(False)

    def shutdown(self):
        # Do not re-dock or show anything while the owning page is being deleted.
        self._closing = True
        self.hide()
