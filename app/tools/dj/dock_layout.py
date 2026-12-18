"""Fixed ordering of independent docks; floating windows never get resized here."""
from PySide6.QtCore import Qt


class DockLayout:
    def __init__(self, workspace, video, playlist):
        self.workspace = workspace
        self.docks = (video, playlist)
        self.topology = None
        self.sizes = None
        self.arranging = False

    def invalidate(self, *_):
        if not self.arranging:
            self.topology = None
            self.sizes = None

    def reflow(self):
        if self.arranging:
            return
        width, height = self.workspace.width(), self.workspace.height()
        right = width >= 850
        area = Qt.DockWidgetArea.RightDockWidgetArea if right else Qt.DockWidgetArea.BottomDockWidgetArea
        vertical, horizontal = Qt.Orientation.Vertical, Qt.Orientation.Horizontal
        docked = tuple(d for d in self.docks if not d.isFloating())
        topology = (area, docked)
        changed = topology != self.topology or any(self.workspace.dockWidgetArea(d) != area for d in docked)
        self.arranging = True
        try:
            if changed:
                # splitDockWidget moves an existing second dock, even if both
                # already occupy the correct area. This enforces the order.
                if docked:
                    first = docked[0]
                    if self.workspace.dockWidgetArea(first) != area:
                        self.workspace.addDockWidget(area, first, vertical)
                    if len(docked) == 2:
                        second = docked[1]
                        if self.workspace.dockWidgetArea(second) != area:
                            self.workspace.addDockWidget(area, second, vertical)
                        self.workspace.splitDockWidget(first, second, vertical)
                self.topology = topology
                self.sizes = None
            if not docked:
                return
            if right:
                column = max(130, width // 3)
                video_height = max(90, column * 9 // 16 + 40)
                heights = (video_height, max(100, height - video_height)) if len(docked) == 2 else ()
                sizes = (column, heights)
                if sizes != self.sizes:
                    self.workspace.resizeDocks([docked[0]], [column], horizontal)
                    if heights:
                        self.workspace.resizeDocks(list(docked), list(heights), vertical)
                    self.sizes = sizes
            else:
                # Keep the video ABOVE the playlist also below the deck workspace.
                heights = (max(110, height // 4), max(100, height // 5)) if len(docked) == 2 else (max(110, height // 3),)
                if heights != self.sizes:
                    self.workspace.resizeDocks(list(docked), list(heights), vertical)
                    self.sizes = heights
        finally:
            self.arranging = False
