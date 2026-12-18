from PySide6.QtCore import Qt, QEvent, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QWidget,QVBoxLayout,QGridLayout,QStackedWidget
from app.config import NAME,VERSION,LOGOS
from app.backend.resolution import saved_resolution, fit_resolution
from .widgets.resize_grip import ResizeGrip
from .titlebar import create_titlebar
from .footer import create_footer
from .home import Home
from .settings_dialog import SettingsDialog
from .media_controller import MediaController


class MainWindow(QWidget):
    def __init__(self):
        super().__init__(None,Qt.WindowType.Window|Qt.WindowType.FramelessWindowHint|Qt.WindowType.WindowSystemMenuHint|Qt.WindowType.WindowMinMaxButtonsHint)
        self.setWindowTitle(f'{NAME} {VERSION}'); self.setWindowIcon(QIcon(str(LOGOS/'Logo_2.ico')))
        self.setMinimumSize(420,420); self.resize(fit_resolution(saved_resolution(), self.screen()))
        self.settings_dialog=None
        self.media=MediaController(self)
        self._bound_screen=None
        self._screen_connected=False
        self.frame=QWidget(); self.frame.setObjectName('mainFrame')
        grid=QGridLayout(self); grid.setContentsMargins(0,0,0,0); grid.setSpacing(0)
        grid.addWidget(self.frame,1,1); grid.setRowStretch(1,1); grid.setColumnStretch(1,1)
        self.grips=[]
        for row,col,edges,cursor in [(0,0,Qt.Edge.TopEdge|Qt.Edge.LeftEdge,Qt.CursorShape.SizeFDiagCursor),(0,1,Qt.Edge.TopEdge,Qt.CursorShape.SizeVerCursor),(0,2,Qt.Edge.TopEdge|Qt.Edge.RightEdge,Qt.CursorShape.SizeBDiagCursor),(1,0,Qt.Edge.LeftEdge,Qt.CursorShape.SizeHorCursor),(1,2,Qt.Edge.RightEdge,Qt.CursorShape.SizeHorCursor),(2,0,Qt.Edge.BottomEdge|Qt.Edge.LeftEdge,Qt.CursorShape.SizeBDiagCursor),(2,1,Qt.Edge.BottomEdge,Qt.CursorShape.SizeVerCursor),(2,2,Qt.Edge.BottomEdge|Qt.Edge.RightEdge,Qt.CursorShape.SizeFDiagCursor)]:
            grip=ResizeGrip(edges,cursor); self.grips.append(grip)
            if row!=1: grip.setFixedHeight(6)
            if col!=1: grip.setFixedWidth(6)
            grid.addWidget(grip,row,col)
        layout=QVBoxLayout(self.frame); layout.setContentsMargins(0,0,0,0); layout.setSpacing(0)
        layout.addWidget(create_titlebar(self))
        self.stack=QStackedWidget(); self.home=Home(self); self.stack.addWidget(self.home)
        layout.addWidget(self.stack,1); layout.addWidget(create_footer(self))
        QTimer.singleShot(0,self.media.start_check)

    def showEvent(self, event):
        super().showEvent(event)
        if not self._screen_connected and self.windowHandle() is not None:
            self.windowHandle().screenChanged.connect(self._bind_screen)
            self._screen_connected=True
            self._bind_screen(self.screen())

    def _bind_screen(self, screen):
        if self._bound_screen is not None:
            try: self._bound_screen.availableGeometryChanged.disconnect(self._screen_geometry_changed)
            except (RuntimeError, TypeError): pass
        self._bound_screen=screen
        if screen is not None: screen.availableGeometryChanged.connect(self._screen_geometry_changed)
        self._screen_geometry_changed()

    def _screen_geometry_changed(self, *_):
        if self.isFullScreen() or self.isMaximized() or self.isMinimized() or self._bound_screen is None: return
        area = self._bound_screen.availableGeometry()
        fitted = fit_resolution((self.width(), self.height()), self._bound_screen)
        if fitted != self.size():
            self.resize(fitted)
            self.move(area.center() - self.rect().center())

    def apply_resolution(self, size):
        if self.isFullScreen() or self.isMaximized(): self.showNormal()
        screen = self.screen()
        self.resize(fit_resolution(size, screen))
        if screen is not None:
            area = screen.availableGeometry(); self.move(area.center() - self.rect().center())

    def open_settings(self):
        if self.settings_dialog is not None:
            self.settings_dialog.raise_(); self.settings_dialog.activateWindow(); return
        dialog=SettingsDialog(self); self.settings_dialog=dialog
        dialog.finished.connect(self._settings_finished)
        dialog.open()

    def _settings_finished(self,result):
        dialog=self.settings_dialog; self.settings_dialog=None
        if dialog is not None: dialog.deleteLater()

    def open_tool(self,page):
        # Future modules must implement a synchronous stop_tasks() that cancels and joins their work.
        if not callable(getattr(page,'stop_tasks',None)):
            raise TypeError('Tool pages must implement stop_tasks()')
        self._close_tool(); self.stack.addWidget(page); self.stack.setCurrentWidget(page)

    def _close_tool(self):
        page=self.stack.currentWidget()
        if page is not self.home and page is not None:
            page.stop_tasks(); self.stack.setCurrentWidget(self.home); self.stack.removeWidget(page); page.deleteLater()

    def close_current(self):
        if self.stack.currentWidget() is self.home: self.request_exit()
        else: self._close_tool()

    def request_exit(self):
        self.close()

    def closeEvent(self,event):
        self._close_tool()
        self.media.stop()
        if self.settings_dialog is not None: self.settings_dialog.reject()
        super().closeEvent(event)

    def changeEvent(self,event):
        super().changeEvent(event)
        if event.type()==QEvent.Type.WindowStateChange and hasattr(self,'fullscreen_button'):
            full=self.isFullScreen()
            self.fullscreen_button.icon_name='restore' if full else 'fullscreen'
            self.fullscreen_button.setToolTip('VOLLBILD VERLASSEN' if full else 'VOLLBILD')
            self.fullscreen_button.setAccessibleName(self.fullscreen_button.toolTip()); self.fullscreen_button.update()
            for grip in self.grips: grip.setVisible(not (full or self.isMaximized()))
