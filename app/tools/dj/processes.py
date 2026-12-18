"""Qt process lifecycles: no shell, disk cache, or untracked child process."""
import json
import sys
from PySide6.QtCore import QObject, QProcess, Signal, QThread
from app.config import ROOT
from app.backend.media.paths import media_file
from .title_info import title_text
from .wave_data import Envelope, duration_from_probe, probe_args, decode_args


def new_process(parent):
    p = QProcess(parent)
    p.setWorkingDirectory(str(ROOT))
    p.setProcessChannelMode(QProcess.ProcessChannelMode.SeparateChannels)
    return p


def terminate(p, graceful=False):
    if p is None: return
    p.blockSignals(True)
    if p.state() != QProcess.ProcessState.NotRunning:
        if graceful:
            p.write(b'quit\n'); p.closeWriteChannel()
            p.waitForFinished(180)
        if p.state() != QProcess.ProcessState.NotRunning:
            p.kill(); p.waitForFinished(-1)
    p.deleteLater()


class WaveProcess(QObject):
    changed = Signal()
    metadata = Signal(str)
    status = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.process = None; self.duration = 0.; self.envelope = None
        self.no_audio = False; self.complete = False
        self.error_text = ''; self.probe_output = bytearray()

    def stop(self):
        p, self.process = self.process, None
        terminate(p)

    def load(self, path):
        self.stop()
        self.path = path; self.duration = 0.; self.envelope = None
        self.no_audio = self.complete = False
        self.probe_output.clear(); self.error_text = ''
        self.changed.emit(); self.status.emit('Wellenform wird geladen …')
        p = self.process = new_process(self)
        p.readyReadStandardOutput.connect(lambda: self._read(p, True))
        p.readyReadStandardError.connect(lambda: self._stderr(p))
        p.finished.connect(lambda code, status: self._done(p, code, status, True))
        p.errorOccurred.connect(lambda _: self._error(p))
        p.start(str(media_file('ffmpeg', 'ffprobe.exe')), probe_args(path))

    def _stderr(self, p):
        if p is self.process:
            self.error_text = (self.error_text + bytes(p.readAllStandardError()).decode('utf-8','replace'))[-3000:]

    def _read(self, p, probe):
        if p is not self.process: return
        raw = bytes(p.readAllStandardOutput())
        if probe:
            self.probe_output.extend(raw)
        elif self.envelope:
            self.envelope.feed(raw)
            self.changed.emit()

    def _error(self, p):
        if p is not self.process: return
        if p.state() == QProcess.ProcessState.NotRunning:
            self.process = None; p.deleteLater()
            self.status.emit('Wellenform: ' + p.errorString())

    def _done(self, p, code, exit_status, probe):
        if p is not self.process: return
        self._read(p, probe); self._stderr(p)
        self.process = None; p.deleteLater()
        if code != 0 or exit_status != QProcess.ExitStatus.NormalExit:
            self.status.emit('Wellenform fehlgeschlagen: ' + (self.error_text.strip() or str(code))); return
        try:
            if probe:
                payload = json.loads(self.probe_output)
                self.probe_output.clear()
                self.metadata.emit(title_text(self.path, payload))
                self.duration, audio = duration_from_probe(payload)
                self.no_audio = not audio
                if audio:
                    self.envelope = Envelope(self.duration)
                    self._decode()
                else:
                    self.complete = True; self.status.emit('Keine Audiospur – Zeitachse verfügbar')
            else:
                self.envelope.finish(); self.complete = True
                self.status.emit('Wellenform bereit')
            self.changed.emit()
        except Exception as exc:
            self.status.emit('Wellenform: ' + str(exc))

    def _decode(self):
        self.error_text = ''
        p = self.process = new_process(self)
        p.readyReadStandardOutput.connect(lambda: self._read(p, False))
        p.readyReadStandardError.connect(lambda: self._stderr(p))
        p.finished.connect(lambda code, status: self._done(p, code, status, False))
        p.errorOccurred.connect(lambda _: self._error(p))
        p.start(str(media_file('ffmpeg', 'ffmpeg.exe')), decode_args(self.path, QThread.idealThreadCount()))


class PlaybackProcess(QObject):
    state = Signal(str, float, float)
    error = Signal(str)
    notice = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.process = None; self.buffer = b''; self.stderr = ''; self.reported = False
        self.video_enabled = True

    def load(self, path, wid, video, *, video_enabled=True, visual=False, start_paused=False):
        self.stop(); self.buffer = b''; self.stderr = ''; self.reported = False
        p = self.process = new_process(self)
        p.readyReadStandardOutput.connect(lambda: self._read(p))
        p.readyReadStandardError.connect(lambda: self._stderr(p))
        p.finished.connect(lambda code, status: self._done(p, code, status))
        p.errorOccurred.connect(lambda _: self._error(p))
        self.video_enabled = video_enabled
        if video and not visual:
            p.started.connect(lambda: self._initial_video(p, video_enabled))
        p.start(sys.executable, ['-s', '-B', '-u', '-m', 'app.tools.dj.playback_entry',
                str(media_file('libmpv', 'libmpv-2.dll')), str(path), str(wid),
                'visual' if visual else '1' if video else '0',
                '1' if (not start_paused if visual else video_enabled) else '0'])

    def _initial_video(self, p, initial):
        if p is self.process and self.video_enabled != initial:
            self.command('video-on' if self.video_enabled else 'video-off')

    def set_video_enabled(self, enabled):
        self.video_enabled = enabled
        self.command('video-on' if enabled else 'video-off')

    def command(self, value):
        p = self.process
        if p is not None and p.state() == QProcess.ProcessState.Running:
            return p.write((value+'\n').encode('ascii')) >= 0
        return False

    def stop(self):
        p, self.process = self.process, None
        terminate(p, graceful=True)

    def _stderr(self, p):
        if p is self.process:
            self.stderr = (self.stderr + bytes(p.readAllStandardError()).decode('utf-8', 'replace'))[-3000:]

    def _read(self, p):
        if p is not self.process: return
        self.buffer += bytes(p.readAllStandardOutput())
        lines = self.buffer.split(b'\n'); self.buffer = lines.pop()
        for line in lines:
            if p is not self.process: return
            try:
                message = json.loads(line); kind = message['type']
                if kind == 'state':
                    self.state.emit(message['state'], float(message['position']), float(message['duration']))
                elif kind == 'error':
                    self.reported = True; self.error.emit(message['message'])
                elif kind == 'notice': self.notice.emit(message['message'])
            except (ValueError, KeyError, TypeError):
                continue

    def _error(self, p):
        if p is self.process and p.state() == QProcess.ProcessState.NotRunning:
            self.reported = True; self.process = None
            self.error.emit(p.errorString()); p.deleteLater()

    def _done(self, p, code, status):
        if p is not self.process: return
        self._read(p); self._stderr(p)
        if p is not self.process: return
        self.process = None; p.deleteLater()
        if not self.reported:
            self.error.emit(self.stderr.strip() or ('Wiedergabeprozess beendet' + (f' ({code})' if code else '')))
