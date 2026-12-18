import json
import sys
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from PySide6.QtCore import QObject, QProcess, Signal
from app.config import ROOT
from .convert import Result
from .publish import publish


class ImageProcess(QObject):
    finished = Signal(object, object, str)

    def __init__(self, path, directory, options, threads, stem, crop, parent=None):
        super().__init__(parent)
        self.path, self.directory = path, Path(directory)
        self.stage = TemporaryDirectory(prefix='.extreme-', dir=directory)
        self.cancelled = self.completed = False
        self.process = QProcess(self)
        self.process.setWorkingDirectory(str(ROOT))
        self.process.setProgram(sys.executable)
        payload = dict(path=str(path), directory=self.stage.name, options=asdict(options),
                       threads=threads, stem=stem, crop=crop)
        self.process.setArguments(['-s', '-B', '-m', 'app.tools.images.process_entry', json.dumps(payload)])
        self.process.finished.connect(self._finished)
        self.process.started.connect(self._started)
        self.process.errorOccurred.connect(self._error)

    def start(self): self.process.start()

    def _started(self):
        if self.cancelled: self.process.kill()

    def cancel(self):
        self.cancelled = True
        if self.process.state() != QProcess.ProcessState.NotRunning: self.process.kill()

    def stop(self):
        self.cancel()
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.waitForFinished(-1)
        if not self.completed: self._complete(None, 'Abgebrochen')

    def _error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self._complete(None, 'Abgebrochen' if self.cancelled else self.process.errorString())

    def _finished(self, code, status):
        if self.completed: return
        if self.cancelled:
            self._complete(None, 'Abgebrochen'); return
        try:
            raw = bytes(self.process.readAllStandardOutput())
            info = json.loads(raw)
            if code != 0 or status != QProcess.ExitStatus.NormalExit or 'error' in info:
                raise ValueError(info.get('error', 'Bildprozess fehlgeschlagen.'))
            staged = Path(self.stage.name) / info['name']
            if staged.parent != Path(self.stage.name) or staged.stat().st_size != info['output']:
                raise ValueError('Unvollständige Bildausgabe.')
            output = publish(staged, self.directory)
            result = Result(output, info['original'], info['output'], info['message'], info.get('ssim'),
                            info.get('guard_limited', False), info.get('target_reached'))
        except Exception as exc:
            self._complete(None, str(exc)); return
        self._complete(result, '')

    def _complete(self, result, error):
        if self.completed: return
        self.completed = True
        try: self.stage.cleanup()
        except OSError as exc: error = (error + ' · ' if error else '') + f'Temporäre Dateien: {exc}'
        self.finished.emit(self.path, result, error)
