"""Bridge the original HTML download to a native Save As dialog."""
from pathlib import Path
from PySide6.QtWidgets import QFileDialog
from PySide6.QtCore import QStandardPaths
from PySide6.QtWebEngineCore import QWebEngineDownloadRequest


def handle_download(owner, request):
    folder = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
    suggested = Path(request.suggestedFileName()).name or 'LETZ_Bookmarks.html'
    filename, _ = QFileDialog.getSaveFileName(owner, 'Bookmark-HTML speichern', str(Path(folder) / suggested), 'HTML (*.html *.htm)')
    if not filename or owner.stopping:
        request.cancel()
        owner.export_status('Export abgebrochen.')
        return
    target = Path(filename)
    if not target.suffix:
        target = target.with_suffix('.html')
    request.setDownloadDirectory(str(target.parent))
    request.setDownloadFileName(target.name)
    owner.downloads.append(request)
    def finished():
        if request in owner.downloads:
            owner.downloads.remove(request)
        if owner.stopping:
            return
        success = request.state() == QWebEngineDownloadRequest.DownloadState.DownloadCompleted
        owner.export_status('Bookmark-HTML exportiert.' if success else 'Export nicht abgeschlossen: ' + request.interruptReasonString())
    request.isFinishedChanged.connect(finished)
    request.accept()
