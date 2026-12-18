from threading import Event
from PySide6.QtCore import QObject, QThread, Signal, Slot
from app.backend.media.paths import FILES, media_directory
from app.backend.media.install import install_group
from app.backend.media.probe import probe_group, Cancelled


class MediaJob(QThread):
    def __init__(self, kinds, source=None, parent=None):
        super().__init__(parent)
        self.kinds, self.source = kinds, source
        self.token = Event()
        self.results = {}
        self.error = ''

    def run(self):
        try:
            if self.source is not None:
                kind = self.kinds[0]
                try:
                    self.results[kind] = install_group(kind, self.source, self.token)
                    return
                except Cancelled:
                    return
                except Exception as exc:
                    self.error = str(exc)
            # On rejected imports recheck the previous installation, if any.
            for kind in self.kinds:
                if self.token.is_set(): return
                self.results[kind] = probe_group(kind, media_directory(kind), self.token)
        except Cancelled:
            pass
        except Exception as exc:
            self.error = str(exc)


class MediaController(QObject):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.results = {kind: {} for kind in FILES}
        self.job = None
        self.closing = False
        self.message = ''

    def start_check(self):
        self._start(tuple(FILES))

    def import_files(self, kind, source):
        self._start((kind,), source)

    def _start(self, kinds, source=None):
        if self.job is not None or self.closing: return
        self.message = ''
        self.job = MediaJob(kinds, source, self)
        self.job.finished.connect(self._finished)
        self.changed.emit()
        self.job.start()

    def checking(self, kind):
        return self.job is not None and kind in self.job.kinds

    @Slot()
    def _finished(self):
        job, self.job = self.job, None
        if job is None: return
        self.results.update(job.results)
        self.message = job.error
        job.deleteLater()
        if not self.closing:
            self.changed.emit()

    def stop(self):
        self.closing = True
        if self.job is not None:
            self.job.token.set()
            self.job.wait()
