import os
from PySide6.QtCore import QThread, QThreadPool


def configure_threads() -> int:
    """Expose every logical CPU available to the process to Qt's worker pool."""
    count = QThread.idealThreadCount()
    if count < 1:
        count = (getattr(os, "process_cpu_count", os.cpu_count)() or 1)
    QThreadPool.globalInstance().setMaxThreadCount(count)
    return count
