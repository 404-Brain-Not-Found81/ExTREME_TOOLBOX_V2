"""Dockable playlist: external URL drops and native internal row moves."""
from pathlib import Path
from PySide6.QtCore import Qt, Signal, QSignalBlocker
from PySide6.QtWidgets import (QAbstractItemView, QFrame, QHBoxLayout, QLabel,
                               QListWidget, QListWidgetItem, QListView, QVBoxLayout,
                               QFileDialog, QDialog, QMessageBox)
from app.ui.buttons.dj import playlist_remove, playlist_clear

from .playlist_file import playlist_directory, save_playlist, load_playlist
from .playlist_delegate import PlaylistDelegate, ROLE, STATUS_ROLE, LABELS


class TrackList(QListWidget):
    files_dropped = Signal(object)
    order_changed = Signal()

    def __init__(self):
        super().__init__()
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction); self.setDragEnabled(True)
        self.setDragDropOverwriteMode(False)
        self.setAcceptDrops(True); self.viewport().setAcceptDrops(True)
        self.setDropIndicatorShown(True); self.setAutoScroll(True)
        self.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.setWordWrap(False)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setUniformItemSizes(True)
        self.setMouseTracking(True)
        self.setSpacing(2)
        self.setItemDelegate(PlaylistDelegate(self))
        self.setStyleSheet('QListWidget {background:#100909; color:#f0d7d7; border:1px solid #633838; outline:0;}')

    @staticmethod
    def paths(event):
        if not event.mimeData().hasUrls(): return []
        return [Path(u.toLocalFile()) for u in event.mimeData().urls() if u.isLocalFile()
                and Path(u.toLocalFile()).suffix.lower() in ('.mp3','.mp4')]

    @staticmethod
    def accepts_external(event):
        mime = event.mimeData()
        return (bool(event.possibleActions() & Qt.DropAction.CopyAction) and mime.hasUrls()
                and any(u.isLocalFile() and Path(u.toLocalFile()).suffix.lower() in ('.mp3','.mp4')
                        for u in mime.urls()))

    def dragEnterEvent(self, event):
        if event.source() is self: super().dragEnterEvent(event)
        elif self.accepts_external(event):
            event.setDropAction(Qt.DropAction.CopyAction); event.accept()
        else: event.ignore()

    def dragMoveEvent(self, event):
        if event.source() is self: super().dragMoveEvent(event)
        elif self.accepts_external(event):
            event.setDropAction(Qt.DropAction.CopyAction); event.accept()
        else: event.ignore()

    def startDrag(self, supported_actions):
        super().startDrag(supported_actions)
        self.order_changed.emit()

    def dropEvent(self, event):
        if event.source() is self:
            super().dropEvent(event)
        else:
            paths = self.paths(event)
            if paths and event.possibleActions() & Qt.DropAction.CopyAction:
                self.files_dropped.emit(paths)
                event.setDropAction(Qt.DropAction.CopyAction); event.accept()
            else: event.ignore()


class PlaylistPanel(QFrame):
    def __init__(self, controller):
        super().__init__(); self.controller = controller
        self.setMinimumSize(130,100)
        self.setStyleSheet('QFrame#playlistPanel {background:#160a0a; border:1px solid #533030;}')
        self.setObjectName('playlistPanel')
        layout = QVBoxLayout(self); layout.setContentsMargins(5,5,5,5); layout.setSpacing(5)
        self.hint = QLabel('MP3 / MP4 · Drag & Drop')
        self.hint.setToolTip('Dateien ablegen, Titel mit der Maus verschieben und per PLAY starten.')
        self.hint.setWordWrap(True); self.hint.setStyleSheet('color:#d2baba;')
        layout.addWidget(self.hint)
        self.list = TrackList(); layout.addWidget(self.list, 1)
        controls = QHBoxLayout(); controls.setSpacing(4); layout.addLayout(controls)
        self.remove_button = playlist_remove.create_button(self.remove_selected)
        self.clear_button = playlist_clear.create_button(self.clear_all)
        controls.addWidget(self.remove_button); controls.addWidget(self.clear_button); controls.addStretch(1)
        self.summary = QLabel('0 Titel'); self.summary.setWordWrap(True); self.summary.setStyleSheet('color:#d2baba;')
        layout.addWidget(self.summary)
        self.list.files_dropped.connect(self.add_files)
        self.list.order_changed.connect(self.reorder)
        self.list.itemSelectionChanged.connect(self.sync_buttons)
        self.sync_buttons()

    def _insert_tracks(self, tracks, *, replace=False):
        self.list.setUpdatesEnabled(False)
        try:
            with QSignalBlocker(self.list):
                if replace: self.list.clear()
                for track in tracks:
                    item = QListWidgetItem(track.path.name)
                    item.setData(ROLE, track.serial)
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsDropEnabled)
                    self._set_row_data(item, track)
                    self.list.addItem(item)
        finally: self.list.setUpdatesEnabled(True)
        self._refresh_summary()

    def add_files(self, paths):
        tracks = self.controller.append(paths)
        self._insert_tracks(tracks)
        if tracks: self.hint.setText('MP3 / MP4 · Drag & Drop')
        else: self.message('Keine gültigen lokalen MP3-/MP4-Dateien.')

    def save_file(self):
        try:
            directory = playlist_directory()
            dialog = QFileDialog(self, 'PLAYLIST_SPEICHERN', str(directory), 'Playlist (*.json)')
            dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
            dialog.setFileMode(QFileDialog.FileMode.AnyFile)
            dialog.setDefaultSuffix('json')
            dialog.selectFile('Playlist.json')
            if dialog.exec() != QDialog.DialogCode.Accepted: return
            destination = Path(dialog.selectedFiles()[0])
            if destination.suffix.lower() != '.json':
                raise ValueError('Bitte einen Dateinamen mit der Endung .json verwenden.')
            save_playlist(destination, (track.path for track in self.controller.entries))
            self.message(f'Playlist gespeichert: {destination.name}')
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, 'PLAYLIST_SPEICHERN', str(exc))

    def load_file(self):
        try:
            source, _ = QFileDialog.getOpenFileName(self, 'PLAYLIST_LADEN',
                                                    str(playlist_directory()), 'Playlist (*.json)')
            if not source: return
            paths = load_playlist(source)
            tracks, missing = self.controller.replace(paths)
            if tracks is not None:
                self._insert_tracks(tracks, replace=True)
                self.message(f'Playlist geladen: {Path(source).name} · {len(tracks)} Titel')
            if missing:
                examples = '\n'.join(str(path) for path in missing[:5])
                if len(missing) > 5: examples += '\n…'
                text = f'{len(missing)} fehlende oder ungültige MP3-/MP4-Dateien.'
                if tracks is None: text += ' Bisherige Playlist bleibt erhalten.'
                else: text += ' Gültige Titel wurden geladen.'
                self.message(text)
                QMessageBox.warning(self, 'PLAYLIST_LADEN', f'{text}\n\n{examples}')
        except (OSError, ValueError, RecursionError) as exc:
            QMessageBox.warning(self, 'PLAYLIST_LADEN', str(exc))

    def reorder(self):
        by_serial = {t.serial: t for t in self.controller.entries}
        ordered = [by_serial.get(self.list.item(i).data(ROLE)) for i in range(self.list.count())]
        if ordered != self.controller.entries and self.controller.reorder(ordered):
            self.list.viewport().update(); self._refresh_summary()

    def remove_selected(self):
        items = self.list.selectedItems()
        serials = {item.data(ROLE) for item in items}
        self.controller.remove([t for t in self.controller.entries if t.serial in serials])
        self.list.setUpdatesEnabled(False)
        try:
            for row in sorted((self.list.row(item) for item in items), reverse=True):
                self.list.takeItem(row)
        finally: self.list.setUpdatesEnabled(True)
        self.list.viewport().update(); self._refresh_summary()

    def clear_all(self):
        self.controller.remove(list(self.controller.entries))
        self.list.clear(); self._refresh_summary()

    def sync_buttons(self):
        self.remove_button.setEnabled(bool(self.list.selectedItems()))
        self.clear_button.setEnabled(self.list.count()>0)

    def message(self, text):
        self.summary.setToolTip(text)
        if self.hint.text() != text: self.hint.setText(text)

    def _refresh_row(self, i, t):
        item = self.list.item(i)
        if item is None or item.data(ROLE) != t.serial: return
        self._set_row_data(item, t)

    def _set_row_data(self, item, t):
        slots = self.controller.slots
        deck = ('A' if slots[0] is t else 'B' if slots[1] is t else '')
        detail = (t.status, deck)
        # QListWidget stores a list QVariant; normalize the returned sequence.
        if tuple(item.data(STATUS_ROLE) or ()) != detail:
            item.setData(STATUS_ROLE, list(detail))
            prefix = f'DECK {deck} · ' if deck else ''
            item.setToolTip(f'{t.path}\n{prefix}{LABELS[t.status]}')
            item.setData(Qt.ItemDataRole.AccessibleTextRole, f'{t.path.name} · {prefix}{LABELS[t.status]}')

    def _refresh_summary(self):
        waiting = sum(not t.started and t.status not in ('error','played') for t in self.controller.entries)
        text = f'{self.list.count()} Titel · {waiting} ausstehend'
        if self.summary.text() != text: self.summary.setText(text)
        if self.hint.text().startswith('Medienkomponenten fehlen:') and not any(t.status == 'waiting' for t in self.controller.entries):
            self.hint.setText('MP3 / MP4 · Drag & Drop')
        self.sync_buttons()

    def refresh_tracks(self, *tracks):
        # Only the one or two affected rows cross the Python/Qt boundary.
        for t in set(tracks):
            try: i = self.controller.entries.index(t)
            except ValueError: continue
            self._refresh_row(i, t)
        self._refresh_summary()

    def refresh(self):
        for i, t in enumerate(self.controller.entries): self._refresh_row(i, t)
        self._refresh_summary()
