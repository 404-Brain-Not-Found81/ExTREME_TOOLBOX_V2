"""One shared, silent visual player, independent of both audio decks."""
from PySide6.QtCore import QObject, Signal
from app.config import LOGOS
from .processes import PlaybackProcess


class MusicVisual(QObject):
    changed = Signal()

    def __init__(self, handle, parent=None):
        super().__init__(parent)
        self.handle = handle
        self.player = PlaybackProcess(self)
        self.player.state.connect(self._state)
        self.player.error.connect(self._error)
        self.ready = False
        self.failed = False
        self.desired = None
        self.message = ''

    def sync(self, enabled, state, *, preload=False):
        # Do not decode video while disabled. Pause when another source is shown,
        # retaining just one player to avoid a new process at each crossfade.
        if not enabled:
            self.stop()
            return
        desired = 'playing' if state == 'playing' else 'paused'
        changed = self.desired != desired
        self.desired = desired
        if self.failed:
            return
        if self.player.process is None:
            if preload or desired == 'playing':
                self.player.load(LOGOS / 'Dancing_Queen.mp4', self.handle(), True, visual=True,
                                 start_paused=desired == 'paused')
        elif changed:
            self.player.command('start' if desired == 'playing' else 'pause')

    def _state(self, state, _position, _duration):
        # A toggle or source change can arrive while the child is starting.
        if self.desired is None or self.failed:
            return
        if state != self.desired:
            self.player.command('start' if self.desired == 'playing' else 'pause')
            return
        if not self.ready:
            self.ready = True
            self.changed.emit()

    def _error(self, message):
        self.failed = True; self.ready = False
        self.message = 'Dancing_Queen-Video: ' + message
        self.player.stop()
        self.changed.emit()

    def stop(self):
        if self.player.process is not None:
            self.player.stop()
        self.ready = self.failed = False
        self.desired = None; self.message = ''
