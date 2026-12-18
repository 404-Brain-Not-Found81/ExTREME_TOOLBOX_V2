"""One independent drag-and-drop deck and its transport controls."""
from pathlib import Path
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QHBoxLayout, QSizePolicy
from app.backend.media.paths import media_file
from app.ui.buttons.dj import start, pause, stop
from .title_info import title_text
from .processes import PlaybackProcess, WaveProcess
from .visuals import Platter


class Deck(QFrame):
    position_changed = Signal(float, float)
    user_action = Signal(str)
    title_changed = Signal()

    def __init__(self, name, video_handle, parent=None):
        super().__init__(parent)
        self.name = name; self.state = 'empty'; self.position = self.duration = 0.
        self.video_handle = video_handle; self.has_video = False; self.video_enabled = True
        self.has_music = False; self.title_info = ""
        self.setObjectName('djDeck'); self.setAcceptDrops(True)
        self.setMinimumWidth(280)
        self.setStyleSheet('QFrame#djDeck { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #393030,stop:.24 #1b1515,stop:1 #2A0101); border: 1px solid #865050; }')
        layout = QVBoxLayout(self); layout.setContentsMargins(10,9,10,10); layout.setSpacing(6)
        self.heading = QLabel(f'DECK {name}'); self.heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.heading.setStyleSheet('font-size: 15px; font-weight: bold; color: #ffe2e2;')
        layout.addWidget(self.heading)
        self.filename = QLabel('MP3 / MP4 HIER ABLEGEN'); self.filename.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.filename.setTextFormat(Qt.TextFormat.PlainText)
        self.filename.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.filename.setStyleSheet('color: #f0c4c4; font-weight: bold;')
        layout.addWidget(self.filename)
        visual = QHBoxLayout(); visual.setSpacing(6); layout.addLayout(visual, 1)
        self.platter = Platter(name); visual.addWidget(self.platter, 1)
        self.play_status = QLabel('Bereit für Drag & Drop'); self.play_status.setWordWrap(True); self.play_status.setTextFormat(Qt.TextFormat.PlainText)
        self.play_status.setStyleSheet('color: #f0d7d7;')
        self.wave_status = QLabel(''); self.wave_status.setWordWrap(True); self.wave_status.setTextFormat(Qt.TextFormat.PlainText); self.wave_status.setStyleSheet('color: #c6aaaa;')
        layout.addWidget(self.play_status); layout.addWidget(self.wave_status)
        controls = QHBoxLayout(); controls.setSpacing(4); layout.addLayout(controls)
        self.start = start.create_button(self); self.pause = pause.create_button(self); self.stop_button = stop.create_button(self)
        for button in (self.start, self.pause, self.stop_button): controls.addWidget(button, 1)
        self.playback = PlaybackProcess(self); self.wave = WaveProcess(self)
        self.playback.state.connect(self._state_changed); self.playback.error.connect(self._error)
        self.playback.notice.connect(lambda text: self.play_status.setText('Wiedergabe: ' + text))
        self.wave.status.connect(self.wave_status.setText)
        self.wave.metadata.connect(self._metadata)
        self._buttons()

    @staticmethod
    def drop_path(event):
        urls = event.mimeData().urls() if event.mimeData().hasUrls() else []
        if len(urls) != 1 or not urls[0].isLocalFile(): return None
        path = Path(urls[0].toLocalFile())
        return path if path.suffix.lower() in ('.mp3','.mp4') else None

    def dragEnterEvent(self, event):
        if self.drop_path(event) is not None and event.possibleActions() & Qt.DropAction.CopyAction:
            event.setDropAction(Qt.DropAction.CopyAction); event.accept()
        else: event.ignore()

    def dragMoveEvent(self, event):
        if self.drop_path(event) is not None and event.possibleActions() & Qt.DropAction.CopyAction:
            event.setDropAction(Qt.DropAction.CopyAction); event.accept()
        else: event.ignore()

    def dropEvent(self, event):
        path = self.drop_path(event)
        if path is None or not path.is_file() or not (event.possibleActions() & Qt.DropAction.CopyAction):
            event.ignore(); return
        self.load(path); event.setDropAction(Qt.DropAction.CopyAction); event.accept()

    @staticmethod
    def missing_components():
        required = (('ffmpeg','ffmpeg.exe'), ('ffmpeg','ffprobe.exe'), ('libmpv','libmpv-2.dll'))
        return [name for kind,name in required if not media_file(kind,name).is_file()]

    def load(self, path, *, automatic=False):
        if not path.is_file():
            self.play_status.setText('Datei nicht verfügbar: ' + path.name)
            return False
        missing = self.missing_components()
        if missing:
            self.play_status.setText('Fehlt: ' + ', '.join(missing) + ' – EINSTELLUNGEN → FFMPEG_&_LIBMPV-2')
            return False
        if not automatic: self.user_action.emit('load')
        self.stop_tasks()
        self.state = 'loading'; self.position = self.duration = 0.
        self.title_info = title_text(path)
        self.filename.setText(path.name); self.filename.setToolTip(str(path))
        self.play_status.setText('Medium wird geladen …'); self.platter.angle = 0.; self.platter.loaded = True
        video = path.suffix.lower() == '.mp4'; self.has_video = video; self.has_music = not video
        wid = self.video_handle() if video else 0
        self.position_changed.emit(0.,0.); self._buttons(); self.platter.update()
        # Independent player and analysis processes start in the same event-loop cycle.
        self.wave.load(path); self.playback.load(path, wid, video, video_enabled=self.video_enabled)
        return True

    def _metadata(self, text):
        if text != self.title_info:
            self.title_info = text
            self.title_changed.emit()

    def set_video_enabled(self, enabled):
        self.video_enabled = enabled
        if self.has_video:
            self.playback.set_video_enabled(enabled)

    def unload(self):
        self.stop_tasks()
        self.position = self.duration = 0.
        self.filename.setText('MP3 / MP4 HIER ABLEGEN'); self.filename.setToolTip('')
        self.play_status.setText('Bereit für Drag & Drop'); self.wave_status.clear()
        self.platter.loaded = False; self.platter.angle = 0.; self.platter.update()
        self.wave.duration = 0.; self.wave.envelope = None
        self.wave.no_audio = self.wave.complete = False
        self.wave.changed.emit(); self.position_changed.emit(0., 0.)

    def command(self, value):
        if self.state not in ('paused','playing','ended'): return
        self.user_action.emit(value)
        if not self.playback.command(value):
            self.user_action.emit('command_failed')
            self.play_status.setText('Wiedergabebefehl nicht angenommen')

    def mix(self, action, gain):
        return self.playback.command(f'{action} {gain:.2f}')

    def _buttons(self):
        self.start.setEnabled(self.state in ('paused','ended'))
        self.pause.setEnabled(self.state == 'playing')
        self.stop_button.setEnabled(self.state in ('paused','playing','ended'))

    def _state_changed(self, state, position, duration):
        changed = self.state != state
        moved = self.position != position or self.duration != duration
        self.state = state; self.position = position; self.duration = duration
        self.platter.playing = state == 'playing'
        self.platter.angle = (position * 200.) % 360. # 33 1/3 rpm, tied to media time
        if moved or changed: self.position_changed.emit(position, duration)
        if changed:
            self._buttons()
        text = {'playing':'WIEDERGABE','paused':'PAUSE' if position > .05 else 'BEREIT',
                'ended':'ENDE – START für Wiederholung'}.get(state, state)
        if self.play_status.text() != text: self.play_status.setText(text)
        if moved or changed: self.platter.update()

    def _error(self, text):
        self.state = 'error'; self.platter.playing = False; self.platter.update()
        self._buttons(); self.play_status.setText('Wiedergabe: ' + text)
        self.position_changed.emit(self.position, self.duration)

    def stop_tasks(self):
        self.wave.stop(); self.playback.stop()
        self.platter.playing = False; self.state = 'empty'; self.has_video = self.has_music = False; self.title_info = ''; self._buttons()
