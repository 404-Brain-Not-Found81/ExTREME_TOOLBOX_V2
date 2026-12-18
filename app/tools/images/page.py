from collections import deque
from functools import partial
from pathlib import Path
from threading import Event
from PySide6.QtCore import Qt, QThreadPool, QStandardPaths, Slot, QEvent, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QBoxLayout, QLabel, QGridLayout,
    QScrollArea, QFileDialog, QMessageBox)
from app.ui.buttons.images import upload, remove, select_all, deselect_all, remove_all, rename, crop, folder
from .card import ImageCard, readable_size
from .controls import Controls
from .worker import Worker
from .inspect_image import inspect_image
from .process_job import ImageProcess
from .rename_dialog import RenameDialog
from .crop_dialog import CropDialog
from .quality import check_cancel
from .input_files import folder_images, supported_files
from .progress import EtaEstimator, format_duration


class ImagePage(QWidget):
    def __init__(self):
        super().__init__(); self.setObjectName('homeBody')
        self.pool = QThreadPool(self); self.pool.setMaxThreadCount(QThreadPool.globalInstance().maxThreadCount())
        self.token = Event(); self.workers = {}; self.cards = {}; self.valid = set(); self.busy = False; self.closing = False
        self.pending = deque(); self.process_job = None; self.directory = None; self.options = None; self.crop_pending = {}; self.done = self.total = self.errors = 0
        self.eta = None; self.in_bytes = self.out_bytes = self.reached = self.limited = 0; self.minimum_ssim = None
        self.clock = QTimer(self); self.clock.setInterval(500); self.clock.timeout.connect(self._update_statistics)
        self.setAcceptDrops(True)
        self._columns = 0; self._toolbar_columns = 0; self._bulk = False
        outer = QVBoxLayout(self); outer.setContentsMargins(10, 10, 10, 10)
        heading = QLabel('BILD_KONVERTER/KOMPRESSOR'); heading.setStyleSheet('font-size: 15px; font-weight: bold;'); heading.setWordWrap(True); outer.addWidget(heading)
        self.split = QBoxLayout(QBoxLayout.Direction.LeftToRight); outer.addLayout(self.split, 1)
        self.left = QScrollArea(); self.left.setWidgetResizable(True); self.left.setMinimumWidth(0)
        body = QWidget(); self.left.setWidget(body)
        layout = QVBoxLayout(body); layout.setContentsMargins(8,8,8,8); layout.setSpacing(8)
        self.toolbar = QGridLayout(); self.toolbar.setSpacing(5)
        self.folder = folder.create_button(self)
        self.upload = upload.create_button(self); self.select_button = select_all.create_button(self)
        self.deselect_button = deselect_all.create_button(self); self.remove = remove.create_button(self); self.remove_all_button = remove_all.create_button(self)
        self.rename_button = rename.create_button(self); self.crop_button = crop.create_button(self)
        self.actions = [self.upload, self.folder, self.select_button, self.deselect_button, self.remove, self.remove_all_button, self.rename_button, self.crop_button]
        for button in self.actions:
            button.setProperty('imageAction', True); button.setMinimumHeight(48); button.setMinimumWidth(0)
        layout.addLayout(self.toolbar)
        self.summary = QLabel(); self.summary.setWordWrap(True); layout.addWidget(self.summary)
        self.grid = QGridLayout(); self.grid.setSpacing(8); layout.addLayout(self.grid)
        layout.addStretch(1)
        self.controls = Controls(self); self.split.addWidget(self.left,2); self.split.addWidget(self.controls,1)
        self.left.viewport().setAcceptDrops(True)
        self.left.viewport().installEventFilter(self)
        self._reflow(force=True); self._refresh_buttons()

    def eventFilter(self, watched, event):
        if watched is self.left.viewport():
            if event.type() == QEvent.Type.Resize: self._reflow()
            elif event.type() in (QEvent.Type.DragEnter, QEvent.Type.DragMove):
                self.dragEnterEvent(event); return True
            elif event.type() == QEvent.Type.Drop:
                self.dropEvent(event); return True
        return super().eventFilter(watched, event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'split') and hasattr(self, 'controls'):
            direction = QBoxLayout.Direction.LeftToRight if self.width() >= 900 else QBoxLayout.Direction.TopToBottom
            if self.split.direction() != direction: self.split.setDirection(direction)
            self._reflow()

    def _reflow(self, force=False):
        width = max(1, self.left.viewport().width() - 24)
        # viewport can still have its pre-layout size during a resize; use the
        # expected share of the new page width as an additional bound.
        expected = self.width()-36 if self.split.direction() == QBoxLayout.Direction.TopToBottom else int((self.width()-36)*2/3)
        width = min(width, max(1,expected))
        columns = max(1, width // 240)
        toolbar_columns = max(1, min(len(self.actions), width // 210))
        if force or columns != self._columns:
            for i in range(self._columns): self.grid.setColumnStretch(i,0)
            for card in self.cards.values(): self.grid.removeWidget(card)
            for i, card in enumerate(self.cards.values()): self.grid.addWidget(card, i//columns, i%columns)
            for i in range(columns): self.grid.setColumnStretch(i,1)
            self._columns = columns
        if force or toolbar_columns != self._toolbar_columns:
            for i in range(self._toolbar_columns): self.toolbar.setColumnStretch(i,0)
            for i, button in enumerate(self.actions):
                self.toolbar.removeWidget(button); self.toolbar.addWidget(button,i//toolbar_columns,i%toolbar_columns)
            for i in range(toolbar_columns): self.toolbar.setColumnStretch(i,1)
            self._toolbar_columns = toolbar_columns

    def showEvent(self, event):
        super().showEvent(event)
        self._reflow()

    def _selected(self, valid_only=False):
        return [path for path,card in self.cards.items() if card.checkbox.isChecked() and (not valid_only or path in self.valid)]

    def _refresh_buttons(self, *_):
        if self._bulk or self.closing: return
        available = not self.busy and not self.workers
        count = len(self.cards); selected = self._selected(); valid_count = sum(path in self.valid for path in selected)
        self.upload.setEnabled(available); self.folder.setEnabled(available)
        self.select_button.setEnabled(available and len(selected)<count)
        self.deselect_button.setEnabled(available and bool(selected))
        self.remove.setEnabled(available and bool(selected))
        self.remove_all_button.setEnabled(available and bool(count))
        self.controls.start.setEnabled(available and bool(valid_count))
        self.rename_button.setEnabled(available and bool(count))
        self.crop_button.setEnabled(available and bool(valid_count if selected else self.valid))
        size = sum(self.cards[p].original_bytes for p in selected)
        self.summary.setText(f'{count} Bilder · {len(selected)} ausgewählt · {valid_count} verarbeitbar · {readable_size(size)}')
        for card in self.cards.values(): card.checkbox.setEnabled(available)

    def _submit(self, path, operation, handler):
        worker = Worker(path, operation); worker.signals.finished.connect(handler, Qt.ConnectionType.QueuedConnection)
        self.workers[path] = worker; self.pool.start(worker)

    def upload_images(self):
        if self.busy or self.workers: return
        files, _ = QFileDialog.getOpenFileNames(self, 'Bilder auswählen', '', 'Bilder (*.png *.jpg *.jpeg *.jpe *.jfif *.webp *.ico *.bmp *.tif *.tiff *.gif);;Alle Dateien (*)')
        self._add_images(files)

    def upload_folder(self):
        if self.busy or self.workers: return
        path = QFileDialog.getExistingDirectory(self, 'Bildordner auswählen')
        if not path: return
        try: self._add_images(folder_images(path))
        except OSError as exc: QMessageBox.warning(self, 'Bildordner', str(exc))

    def dragEnterEvent(self, event):
        if not self.busy and not self.workers and event.mimeData().hasUrls() and any(url.isLocalFile() for url in event.mimeData().urls()):
            event.acceptProposedAction()
        else: event.ignore()

    def dropEvent(self, event):
        if self.busy or self.workers: event.ignore(); return
        paths = []
        try:
            for url in event.mimeData().urls():
                if not url.isLocalFile(): continue
                p = Path(url.toLocalFile())
                if p.is_dir(): paths.extend(folder_images(p))
                else: paths.append(p)
            self._add_images(supported_files(paths)); event.acceptProposedAction()
        except OSError as exc: QMessageBox.warning(self, 'Bildimport', str(exc)); event.ignore()

    def _add_images(self, files):
        if self.busy or self.workers or not files: return
        # Fresh token after a previous cancellation.
        self.token = Event()
        self._bulk = True
        try:
            for name in files:
                path = Path(name).resolve()
                if path in self.cards: continue
                card = ImageCard(path, self._refresh_buttons); self.cards[path] = card
                i = len(self.cards)-1; self.grid.addWidget(card,i//self._columns,i%self._columns)
                self._submit(path, partial(self._inspect, token=self.token), self._loaded)
        finally:
            self._bulk = False
        self._refresh_buttons()

    @staticmethod
    def _inspect(path, token, crop=None):
        check_cancel(token); result = inspect_image(path, crop); check_cancel(token); return result

    @Slot(object, object, str)
    def _loaded(self, path, result, error):
        self.workers.pop(path, None)
        if self.closing or path not in self.cards: return
        card = self.cards[path]
        edited = path in self.crop_pending
        proposed = self.crop_pending.pop(path, None)
        if error: card.set_status(error)
        else:
            if edited: card.crop = proposed
            card.set_result(result); self.valid.add(path)
        # Avoid scanning every card for every completed thumbnail.
        if not self.workers: self._refresh_buttons()

    def _set_selection(self, checked):
        if self.busy or self.workers: return
        self._bulk = True
        try:
            for card in self.cards.values(): card.checkbox.setChecked(checked)
        finally: self._bulk = False
        self._refresh_buttons()

    def select_all(self): self._set_selection(True)
    def deselect_all(self): self._set_selection(False)

    def _remove_paths(self, paths):
        if self.busy or self.workers: return
        for path in paths:
            card = self.cards.pop(path); self.valid.discard(path)
            self.grid.removeWidget(card); card.hide(); card.deleteLater()
        self._reflow(force=True); self._refresh_buttons()

    def remove_selected(self): self._remove_paths(self._selected())
    def remove_all(self): self._remove_paths(list(self.cards))

    def _edit_paths(self, valid_only=False):
        paths = self._selected() or list(self.cards)
        return [p for p in paths if not valid_only or p in self.valid]

    def rename_images(self):
        if self.busy or self.workers: return
        paths = self._edit_paths()
        if not paths: return
        dialog = RenameDialog(self, paths)
        try:
            if dialog.exec():
                for path, stem in dialog.changes.items():
                    self.cards[path].set_output_stem(stem)
        finally: dialog.deleteLater()

    def crop_images(self):
        if self.busy or self.workers: return
        paths = self._edit_paths(valid_only=True)
        if not paths: return
        dialog = CropDialog(self, paths)
        try:
            if not dialog.exec() or not dialog.changes: return
            self.token = Event()
            self.crop_pending = dialog.changes.copy()
            for path, box in self.crop_pending.items():
                self.cards[path].set_status('Vorschau wird aktualisiert …')
                self._submit(path, partial(self._inspect, token=self.token, crop=box), self._loaded)
            self._refresh_buttons()
        finally: dialog.deleteLater()

    def start_processing(self):
        selected = self._selected(valid_only=True)
        if self.busy or self.workers or not selected: return
        options = self.controls.options()
        if options.format == 'ORIGINAL' and options.compression is None and not any(self.cards[p].crop is not None or self.cards[p].output_stem is not None for p in selected):
            QMessageBox.information(self, 'BILD_KONVERTER/KOMPRESSOR', 'Bitte Konvertierung, Komprimierung oder eine Bildänderung auswählen.'); return
        desktop = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DesktopLocation)
        if not desktop:
            QMessageBox.warning(self, 'Ausgabe', 'Desktop-Pfad konnte nicht ermittelt werden.'); return
        directory = Path(desktop) / 'ExTREM_PICS'
        try: directory.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            QMessageBox.warning(self, 'Ausgabe', str(exc)); return
        self.controls.destination.setText(f'Ausgabe: {directory}')
        self.token = Event(); self.busy = True; self.done = self.errors = 0; self.total = len(selected)
        self.in_bytes = self.out_bytes = self.reached = self.limited = 0; self.minimum_ssim = None
        self.eta = EtaEstimator(sum(self.cards[p].pixel_count for p in selected)); self.clock.start(); self._update_statistics()
        self.pending = deque(selected)
        self.directory = directory; self.options = options
        self.controls.set_busy(True); self.controls.progress.setRange(0,self.total); self.controls.progress.setValue(0)
        for path in selected: self.cards[path].set_status('Wartet …')
        self._refresh_buttons(); self._next_image()

    def _next_image(self):
        if self.closing: return
        if self.token.is_set():
            while self.pending:
                self.cards[self.pending.popleft()].set_status('Abgebrochen'); self.done += 1; self.errors += 1
        if self.pending:
            path = self.pending.popleft()
            self.cards[path].set_status('Wird verarbeitet …')
            self.controls.status.setText(f'Bild {self.done+1} von {self.total}: {self.cards[path].name.text()}')
            card = self.cards[path]
            try:
                job = ImageProcess(path, self.directory, self.options, self.pool.maxThreadCount(), card.output_stem, card.crop, self)
                self.process_job = job; job.finished.connect(self._processed); job.start()
            except Exception as exc:
                self._processed(path, None, str(exc))
            return
        self.busy = False; self.options = None; self.controls.set_busy(False); self.clock.stop(); self._update_statistics()
        self.controls.progress.setValue(self.done)
        self.controls.status.setText(f'{self.done-self.errors}/{self.total} gespeichert · {self.errors} nicht gespeichert' + (' · Abbruch' if self.token.is_set() else ''))
        self._refresh_buttons()

    @Slot(object, object, str)
    def _processed(self, path, result, error):
        job = self.process_job; self.process_job = None
        if job is not None: job.deleteLater()
        if self.closing: return
        self.done += 1
        if self.eta is not None: self.eta.add(self.cards[path].pixel_count)
        if error:
            self.errors += 1; self.cards[path].set_status(error)
        else:
            self.in_bytes += result.original_bytes; self.out_bytes += result.output_bytes
            self.reached += int(result.target_reached is True); self.limited += int(result.guard_limited)
            if result.ssim is not None:
                self.minimum_ssim = result.ssim if self.minimum_ssim is None else min(self.minimum_ssim, result.ssim)
            self.cards[path].set_status(f'{readable_size(result.output_bytes)} · {result.message}', f'{result.path}\n{result.message}')
        self.controls.progress.setValue(self.done); self._update_statistics(); QTimer.singleShot(0, self._next_image)

    def _update_statistics(self):
        if self.eta is None: return
        elapsed = format_duration(self.eta.elapsed())
        remaining = format_duration(self.eta.remaining()) if self.busy else '—'
        size = f'{readable_size(self.in_bytes)} → {readable_size(self.out_bytes)}'
        saving = f' · {(1-self.out_bytes/self.in_bytes)*100:+.2f} %' if self.in_bytes else ''
        quality = f' · Min. SSIM {self.minimum_ssim:.5f}' if self.minimum_ssim is not None else ''
        self.controls.statistics.setText(f'Dauer {elapsed} · Rest ≈ {remaining}\n{size}{saving}\nZiel erreicht: {self.reached} · Qualitätsschutz: {self.limited}{quality}')

    def open_output_folder(self):
        desktop = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DesktopLocation)
        if not desktop: QMessageBox.warning(self, 'Ausgabe', 'Desktop-Pfad konnte nicht ermittelt werden.'); return
        path = Path(desktop) / 'ExTREM_PICS'
        try: path.mkdir(parents=True, exist_ok=True)
        except OSError as exc: QMessageBox.warning(self, 'Ausgabe', str(exc)); return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def cancel_processing(self):
        if not self.busy: return
        self.token.set(); self.controls.cancel.setEnabled(False); self.controls.status.setText('Abbruch läuft …')
        if self.process_job is not None: self.process_job.cancel()

    def stop_tasks(self):
        self.closing = True; self.clock.stop(); self.token.set(); self.pending.clear()
        if self.process_job is not None: self.process_job.stop()
        self.pool.clear(); self.pool.waitForDone(); self.workers.clear()
