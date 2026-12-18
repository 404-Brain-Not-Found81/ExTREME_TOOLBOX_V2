"""Native 40/60 text counter with one cancellable analysis/import worker."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, QTimer
from PySide6.QtGui import QColor, QLinearGradient, QTextOption
from PySide6.QtWidgets import (QAbstractItemView, QFileDialog, QFrame, QGridLayout,
                               QHBoxLayout, QHeaderView, QPlainTextEdit, QScrollArea,
                               QSizePolicy, QStyledItemDelegate, QTableView, QVBoxLayout, QWidget)
from app.ui.widgets.metal_button import MetalButton
from app.tools.web.widgets import NativePage, bar, copy, error, label, status_label
from .documents import read_document
from .logic import analyze, Cancelled, duration, number, percentage


METRICS = (('ZEICHEN', 'characters'), ('WÖRTER', 'words'),
           ('OHNE LEERZEICHEN', 'nonspace'), ('ABSÄTZE', 'paragraphs'),
           ('BUCHSTABEN', 'letters'), ('ZAHLEN', 'digits'),
           ('LESEZEIT', 'reading_seconds'), ('SPRECHZEIT', 'speaking_seconds'))


class FrequencyModel(QAbstractTableModel):
    """Only the current display result; no per-row widgets or search index."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.rows = ()
        self.total = 0

    def replace(self, result=None):
        self.beginResetModel()
        self.rows = result.frequencies if result is not None else ()
        self.total = result.words if result is not None else 0
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else 4

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return ('WORT', 'ANTEIL', 'ANZAHL', '%')[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        word, count = self.rows[index.row()]
        col = index.column()
        if role == Qt.ItemDataRole.DisplayRole:
            if col == 0: return word
            if col == 1: return ''
            if col == 2: return number(count)
            if col == 3: return percentage(count, self.total)
        if role == Qt.ItemDataRole.UserRole and col == 1:
            return count / self.total
        if role == Qt.ItemDataRole.ToolTipRole:
            return f'{word}\n{number(count)} × · {percentage(count, self.total)}'
        if role == Qt.ItemDataRole.TextAlignmentRole and col >= 2:
            return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        return None


class ShareDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        fraction = index.data(Qt.ItemDataRole.UserRole) or 0.0
        track = option.rect.adjusted(6, 8, -6, -8)
        if track.width() <= 0 or track.height() <= 0:
            return
        painter.save()
        painter.fillRect(track, QColor('#301717'))
        width = min(track.width(), round(track.width() * fraction))
        if width:
            fill = track.adjusted(0, 0, width - track.width(), 0)
            gradient = QLinearGradient(fill.left(), fill.top(), fill.left(), fill.bottom())
            gradient.setColorAt(0, QColor('#b94b32'))
            gradient.setColorAt(.46, QColor('#871700'))
            gradient.setColorAt(1, QColor('#481006'))
            painter.fillRect(fill, gradient)
        painter.restore()


class CharacterCounterPage(NativePage):
    def __init__(self):
        super().__init__()
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='zeichenzaehler')
        self._future = self._cancel = self._kind = self._job_revision = None
        self._revision = 0
        self._pending_file = None
        self._dirty = self._closed = False
        self._importing = False
        layout = QVBoxLayout(self)
        self.heading(layout, 'ZEICHENZÄHLER', 'Text- und Zahlenanalyse · Unicode · lokale Dokumente', 'count')
        split = QHBoxLayout(); split.setSpacing(9); layout.addLayout(split, 1)

        left = QWidget(); left.setObjectName('nativeHeader'); left.setAttribute(Qt.WidgetAttribute.WA_StyledBackground); left.setMinimumWidth(0)
        left.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        left_layout = QVBoxLayout(left); left_layout.setContentsMargins(10, 10, 10, 10)
        title = label('TEXTEINGABE'); title.setObjectName('nativeTitle'); left_layout.addWidget(title)
        self.editor = QPlainTextEdit(); self.editor.setPlaceholderText('Text oder Zahlenstring hier eingeben oder einfügen …')
        self.editor.setWordWrapMode(QTextOption.WrapMode.WrapAnywhere)
        self.editor.setMinimumWidth(0)
        self.editor.setStyleSheet('QPlainTextEdit { background: #100909; color: #f1e7e7; border: 1px solid #754343; padding: 8px; selection-background-color: #752020; } QPlainTextEdit:focus { border-color: #ef6666; }')
        left_layout.addWidget(self.editor, 1); split.addWidget(left, 2)

        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setMinimumWidth(0)
        scroll.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        right = QWidget(); right.setObjectName('nativeHeader'); right.setAttribute(Qt.WidgetAttribute.WA_StyledBackground); right.setMinimumWidth(290)
        column = QVBoxLayout(right); column.setContentsMargins(10,10,10,10); column.setSpacing(8)
        title = label('INFORMATION & STATISTIK'); title.setObjectName('nativeTitle'); column.addWidget(title)
        grid = QGridLayout(); grid.setSpacing(6); column.addLayout(grid)
        self.values = {}
        for i, (name, field) in enumerate(METRICS):
            card = QFrame(); card.setStyleSheet('QFrame { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #302525,stop:0.5 #171111,stop:1 #210707); border: 1px solid #553030; } QLabel { background: transparent; border: none; }')
            inner = QVBoxLayout(card); inner.setContentsMargins(8,6,8,6); inner.setSpacing(3)
            caption = label(name); caption.setStyleSheet('font-weight: bold; color: #e6baba;'); inner.addWidget(caption)
            value = label('0'); value.setStyleSheet('font-weight: bold; font-size: 19px; color: #fff1f1;'); inner.addWidget(value)
            self.values[field] = value
            grid.addWidget(card, i // 2, i % 2)
        grid.setColumnStretch(0, 1); grid.setColumnStretch(1, 1)
        title = label('HÄUFIGSTE WÖRTER'); title.setObjectName('nativeTitle'); column.addWidget(title)
        self.frequency_info = label('0 verschiedene Wörter · Anteil an allen Wörtern'); column.addWidget(self.frequency_info)
        self.model = FrequencyModel(self)
        self.table = QTableView(); self.table.setModel(self.model); self.table.setItemDelegateForColumn(1, ShareDelegate(self.table))
        self.table.setAlternatingRowColors(True); self.table.setWordWrap(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().hide(); self.table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        self.table.verticalHeader().setDefaultSectionSize(30)
        header = self.table.horizontalHeader(); header.setMinimumSectionSize(55)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed); self.table.setColumnWidth(2, 88)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed); self.table.setColumnWidth(3, 92)
        self.table.setMinimumHeight(190); column.addWidget(self.table, 1)
        self.open_button = self._action('DATEI ÖFFNEN', 'folder', self._open_file)
        self.copy_button = self._action('KOPIEREN', 'copy', self._copy)
        self.clear_button = self._action('LEEREN', 'trash', self._clear)
        bar(column, self.open_button, self.copy_button, self.clear_button)
        self.status = status_label('Bereit.'); column.addWidget(self.status)
        scroll.setWidget(right); split.addWidget(scroll, 3)
        self._debounce = QTimer(self); self._debounce.setSingleShot(True); self._debounce.setInterval(160)
        self._debounce.timeout.connect(self._start_analysis)
        self._poll = QTimer(self); self._poll.setInterval(35); self._poll.timeout.connect(self._finish_job)
        self.editor.textChanged.connect(self._changed)
        self._show_result(analyze(''))

    def _action(self, text, icon, callback):
        button = MetalButton(text, icon)
        button.setProperty('metalAccent', '#871700')
        button.setMinimumWidth(button.fontMetrics().horizontalAdvance(text) + 48)
        button.clicked.connect(callback)
        return button

    def _text(self):
        # Unlike toPlainText(), raw text preserves nonbreaking spaces. Qt uses
        # U+2029 for paragraph separators; expose conventional LF line endings.
        return self.editor.document().toRawText().replace('\u2029', '\n')

    def _show_result(self, result):
        for field, value in self.values.items():
            raw = getattr(result, field)
            value.setText(duration(raw) if field.endswith('_seconds') else number(raw))
        self.model.replace(result)
        self.frequency_info.setText(f'{number(len(result.frequencies))} verschiedene Wörter · Anteil an allen Wörtern')

    def _changed(self):
        if self._closed:
            return
        self._revision += 1
        self._dirty = True
        if self._kind == 'analysis' and self._cancel is not None:
            self._cancel.set()
        # Do not repeatedly repaint the same pending state during rapid typing.
        if self.values['characters'].text() != '…':
            for value in self.values.values():
                value.setText('…')
            if self.model.rows:
                self.model.replace()
            self.frequency_info.setText('Wortanteile werden berechnet …')
        self.status.setText('Text wird analysiert …')
        self._debounce.start()

    def _start_analysis(self):
        if self._closed or self._future is not None or not self._dirty or self._pending_file is not None:
            return
        self._dirty = False
        self._start_job('analysis', analyze, self._text(), self._revision)

    def _start_job(self, kind, function, argument, revision):
        self._kind = kind
        self._job_revision = revision
        self._cancel = Event()
        self._future = self._pool.submit(function, argument, self._cancel)
        self._poll.start()

    def _finish_job(self):
        if self._future is None or not self._future.done():
            return
        future, kind, revision = self._future, self._kind, self._job_revision
        self._future = self._kind = self._cancel = self._job_revision = None
        self._poll.stop()
        try:
            result = future.result()
        except Cancelled:
            pass
        except Exception as exc:
            if kind == 'import':
                self._importing = False
                self.editor.setReadOnly(False); self.open_button.setEnabled(True); self.clear_button.setEnabled(True)
                self.status.setText('Datei konnte nicht geöffnet werden.'); error(self, exc)
            elif revision == self._revision:
                self.status.setText('Analyse fehlgeschlagen.'); error(self, exc)
        else:
            if kind == 'import':
                self._importing = False
                self.editor.setReadOnly(False); self.open_button.setEnabled(True); self.clear_button.setEnabled(True)
                # Explicitly schedule even when importing an identical/empty document.
                previous = self._revision
                self.editor.setPlainText(result)
                if previous == self._revision:
                    self._changed()
                self._debounce.stop()
            elif revision == self._revision:
                self._show_result(result)
                self.status.setText('Analyse abgeschlossen · Lesen: 200, Sprechen: 130 Wörter/min')
        if self._pending_file is not None:
            path, self._pending_file = self._pending_file, None
            self._start_job('import', read_document, path, self._revision)
        elif self._dirty and not self._debounce.isActive():
            self._start_analysis()

    def _open_file(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Text- oder Word-Datei öffnen', '',
            'Text und Word (*.txt *.docx *.doc *.gdoc);;Textdateien (*.txt);;Word-Dokumente (*.docx *.doc);;Google-Docs-Verweis (*.gdoc)')
        if not path or self._closed:
            return
        self._importing = True; self.editor.setReadOnly(True)
        self.open_button.setEnabled(False); self.clear_button.setEnabled(False)
        self.status.setText('Datei wird lokal eingelesen …')
        self._debounce.stop()
        if self._future is not None:
            self._pending_file = path
            self._dirty = True
            self._cancel.set()
        else:
            self._start_job('import', read_document, path, self._revision)

    def _copy(self):
        copy(self._text())
        if not self._importing:
            self.status.setText('Vollständiger Text kopiert.')

    def _clear(self):
        self.editor.clear()
        self.editor.setFocus()

    def stop_tasks(self):
        if self._closed:
            return
        self._closed = True
        self._debounce.stop(); self._poll.stop()
        self._pending_file = None
        if self._cancel is not None:
            self._cancel.set()
        self._pool.shutdown(wait=True, cancel_futures=True)
