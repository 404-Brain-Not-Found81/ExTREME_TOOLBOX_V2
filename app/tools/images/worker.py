from PySide6.QtCore import QObject, QRunnable, Signal, Slot
from .quality import Cancelled


class WorkerSignals(QObject):
    finished = Signal(object, object, str)


class Worker(QRunnable):
    def __init__(self, path, operation):
        super().__init__()
        self.path = path
        self.operation = operation
        self.signals = WorkerSignals()

    @Slot()
    def run(self):
        try:
            result = self.operation(self.path)
        except Cancelled:
            self.signals.finished.emit(self.path, None, 'Abgebrochen')
        except Exception as exc:
            self.signals.finished.emit(self.path, None, str(exc))
        else:
            self.signals.finished.emit(self.path, result, '')
