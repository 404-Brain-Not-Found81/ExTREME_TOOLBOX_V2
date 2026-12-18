"""Fullscreen for the detached video dock without creating a new media player."""
import os
from PySide6.QtCore import Qt, QTimer, QEvent, Signal, QSize
from PySide6.QtGui import QKeySequence, QShortcut, QPainter, QColor
from PySide6.QtWidgets import QWidget
from .floating_dock import FloatingDock


class EmptyTitle(QWidget):
    """A genuine zero-height custom title, not a hidden regular title bar."""
    def __init__(self, parent):
        super().__init__(parent)
        self.setFixedSize(0, 0)

    def sizeHint(self): return QSize(0, 0)
    def minimumSizeHint(self): return QSize(0, 0)


class VideoDock(FloatingDock):
    fullscreen_changed = Signal(bool)

    def __init__(self, parent):
        super().__init__('VIDEO', parent)
        self._previous_geometry = None
        self._switching = False
        self._normal_title = None
        self._normal_style = None
        self._empty_title = EmptyTitle(self)
        self._empty_title.hide()
        self._escape = QShortcut(QKeySequence('Esc'), self)
        self._escape.setContext(Qt.ShortcutContext.WindowShortcut)
        self._escape.setAutoRepeat(False)
        self._escape.setEnabled(False)
        self._escape.activated.connect(self.exit_fullscreen)
        self._escape_timer = QTimer(self)
        self._escape_timer.setInterval(30)
        self._escape_timer.timeout.connect(self._check_native_escape)
        self._user32 = None
        self._escape_down = False
        if os.name == 'nt':
            # The foreign libmpv HWND can own keyboard focus; Qt's shortcut alone
            # then cannot receive Escape. Never register a global hotkey.
            import ctypes as c
            from ctypes import wintypes as w
            user32 = c.WinDLL('user32', use_last_error=True)
            user32.GetForegroundWindow.argtypes = []
            user32.GetForegroundWindow.restype = w.HWND
            user32.GetAncestor.argtypes = [w.HWND, w.UINT]
            user32.GetAncestor.restype = w.HWND
            user32.GetAsyncKeyState.argtypes = [c.c_int]
            user32.GetAsyncKeyState.restype = c.c_short
            self._user32 = user32

    def toggle_floating(self):
        if self._previous_geometry is not None:
            self.exit_fullscreen()
        super().toggle_floating()

    def toggle_fullscreen(self):
        if self._closing or not self.isFloating():
            return
        if self._previous_geometry is not None:
            self.exit_fullscreen()
            return
        self._previous_geometry = self.saveGeometry()
        self._switching = True
        try:
            self._normal_title = self.titleBarWidget()
            self._normal_style = self.styleSheet()
            if self._normal_title is not None:
                self._normal_title.hide()
            # Keeping a custom title widget also suppresses native decorations.
            self.setTitleBarWidget(self._empty_title)
            self._empty_title.show()
            self.setStyleSheet('QDockWidget { background:#000; border:0px; padding:0px; margin:0px; }'
                               'QDockWidget::title { background:#000; border:0px; padding:0px; margin:0px; }')
            self.widget().set_fullscreen(True)
            self._escape.setEnabled(True)
            self.showFullScreen()
        finally:
            self._switching = False
        self.raise_(); self.activateWindow(); self.setFocus(Qt.FocusReason.OtherFocusReason)
        if self._user32 is not None:
            self._escape_down = bool(self._user32.GetAsyncKeyState(0x1B) & 0x8000)
            self._escape_timer.start()
        self.fullscreen_changed.emit(True)

    def _check_native_escape(self):
        if self._previous_geometry is None or self._user32 is None:
            self._escape_timer.stop()
            return
        user32 = self._user32
        foreground = user32.GetForegroundWindow()
        own_window = user32.GetAncestor(foreground, 2) == int(self.winId()) if foreground else False
        down = bool(user32.GetAsyncKeyState(0x1B) & 0x8000)
        if own_window and down and not self._escape_down:
            self.exit_fullscreen()
        self._escape_down = down

    def _restore_controls(self):
        self._escape.setEnabled(False)
        self._escape_timer.stop()
        self.setTitleBarWidget(self._normal_title)
        self._empty_title.hide()
        if self._normal_title is not None:
            self._normal_title.show()
        if self._normal_style is not None:
            self.setStyleSheet(self._normal_style)
        self._normal_title = self._normal_style = None
        self.widget().set_fullscreen(False)

    def exit_fullscreen(self):
        geometry = self._previous_geometry
        if geometry is None:
            return
        self._previous_geometry = None
        self._restore_controls()
        if self.isFloating() and not self._closing:
            self.showNormal()
            self.restoreGeometry(geometry)
            self.raise_(); self.activateWindow()
        self.fullscreen_changed.emit(False)

    def paintEvent(self, event):
        if self._previous_geometry is not None:
            # Never paint the platform dock frame/title during fullscreen.
            painter = QPainter(self); painter.fillRect(self.rect(), QColor('#000000')); painter.end()
        else:
            super().paintEvent(event)

    def changeEvent(self, event):
        super().changeEvent(event)
        # Also restore the controls if the OS exits fullscreen (e.g. system menu).
        if (event.type() == QEvent.Type.WindowStateChange and
                getattr(self, '_previous_geometry', None) is not None and
                not self._switching and not self.isFullScreen()):
            self.exit_fullscreen()

    def closeEvent(self, event):
        if not self._closing:
            self.exit_fullscreen()
        super().closeEvent(event)

    def shutdown(self):
        self._closing = True
        self._previous_geometry = None
        self._escape.setEnabled(False)
        self._escape_timer.stop()
        super().shutdown()
