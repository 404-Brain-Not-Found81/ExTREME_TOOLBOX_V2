"""Native MP4 conversion page, with independent import/conversion workers and a result window."""
from collections import deque
from pathlib import Path
from PySide6.QtCore import Qt, QThread, Signal, Slot, QStandardPaths, QUrl, QSize
from PySide6.QtGui import QPixmap, QDesktopServices, QIcon
from PySide6.QtWidgets import (QVBoxLayout, QHBoxLayout, QDialog, QFileDialog, QScrollArea,
    QWidget, QFormLayout, QLineEdit, QCheckBox, QProgressBar, QFrame, QSplitter, QBoxLayout, QSizePolicy, QMessageBox)
from app.config import LOGOS
from app.ui.styles import NATIVE_TOOL_STYLESHEET
from app.tools.web.widgets import NativePage, label, status_label, button, bar, error, vector_icon
from app.ui.widgets.metal_button import MetalButton
from app.tools.images.card import readable_size
from .engine import Runner, collect, executables, default_stem, validate_stem, renamed_tags, FIELDS, Cancelled


class Job(QThread):
    loaded = Signal(object)
    failed = Signal(object, str)
    progress = Signal(object, int)
    result = Signal(object, object, object)
    notice = Signal(str)

    def __init__(self, parent, paths=None, tasks=None, folder=None, known=()):
        super().__init__(parent)
        self.runner = Runner(*executables()); self.paths = paths; self.tasks = tasks; self.folder = folder; self.known = set(known)

    def run(self):
        try:
            if self.paths is not None:
                for path in collect(self.paths, self.runner.check):
                    if path in self.known: continue
                    self.known.add(path)
                    try: self.loaded.emit(self.runner.inspect(path))
                    except Cancelled: raise
                    except Exception as exc: self.failed.emit(path, str(exc))
            else:
                self.folder.mkdir(parents=True, exist_ok=True)
                for media, tags, stem in self.tasks:
                    self.runner.check(); self.progress.emit(media.path, 0)
                    try:
                        dest = self.runner.convert(media, tags, stem, self.folder, lambda n: self.progress.emit(media.path, n))
                        self.result.emit(media, tags, dest)
                    except Cancelled: raise
                    except Exception as exc: self.failed.emit(media.path, str(exc))
        except Cancelled: self.notice.emit('Vorgang abgebrochen.')
        except Exception as exc: self.notice.emit(str(exc))


# Local extensions of the shared metallic design; other tools remain unchanged.
CONVERTER_STYLE = NATIVE_TOOL_STYLESHEET + """
QFrame#mpPanel { background: #171111; border: 1px solid #553030; }
QWidget#mpBand, QFrame#mpMetric { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #393030,stop:0.48 #211717,stop:0.51 #141010,stop:1 #210707); border: 1px solid #553030; }
QLabel#mpSection { color: #ef9090; font-size: 11px; font-weight: bold; }
QLabel#mpHeading { color: #fff1f1; font-size: 17px; font-weight: bold; }
QLabel#mpNumber { color: #fff1f1; font-size: 24px; font-weight: bold; }
QLabel#mpAccentNumber { color: #ff8e8e; font-size: 24px; font-weight: bold; }
QLabel#mpMuted { color: #baaaaa; }
QLabel#mpEmptyTitle { color: #f1e7e7; font-weight: bold; font-size: 14px; }
QWidget#mpList { background: #151111; }
QScrollArea#mpScroll { border: none; background: #151111; }
QFrame#mpCard { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #2c2323,stop:1 #171111); border: 2px solid #553030; }
QFrame#mpCard[selected="true"] { background: #482020; border: 2px solid #ff8585; }
QFrame#mpCard QCheckBox::indicator { width: 15px; height: 15px; border: 1px solid #906060; background: #140909; }
QFrame#mpCard QCheckBox::indicator:checked { background: #ae3030; border: 2px solid #f1d0d0; }
QFrame#mpCard QCheckBox::indicator:disabled { background: #454040; border-color: #686060; }
QLabel#mpCardStatus { color: #e6baba; font-weight: bold; }
QProgressBar { background: #100909; border: 1px solid #684343; color: #fff1f1; text-align: center; min-height: 16px; }
QProgressBar::chunk { background: #a42d2d; }
"""


def named_label(text, name):
    widget = label(text)
    widget.setObjectName(name)
    if name in ('imageName','mpMuted','mpCardStatus'):
        policy=widget.sizePolicy(); policy.setHorizontalPolicy(QSizePolicy.Policy.Ignored); policy.setHeightForWidth(True); widget.setSizePolicy(policy)
    return widget


def action(text, icon, callback, tooltip=None):
    widget = MetalButton(text, icon)
    widget.setMinimumWidth(widget.fontMetrics().horizontalAdvance(text) + 52)
    widget.setToolTip(tooltip or text)
    widget.clicked.connect(lambda: callback())
    return widget


def band(parent, caption, title=None):
    widget = QWidget(); widget.setObjectName('mpBand')
    layout = QVBoxLayout(widget); layout.setContentsMargins(12, 8, 12, 8); layout.setSpacing(5)
    layout.addWidget(named_label(caption, 'mpSection'))
    if title: layout.addWidget(named_label(title, 'mpHeading'))
    parent.addWidget(widget)
    return layout


class Card(QFrame):
    clicked = Signal(object)

    def __init__(self, media, tags=None, dest=None, pixmap=None):
        super().__init__(); self.setObjectName('mpCard'); self.setProperty('selected', False)
        self.media = media; self.dest = dest; self.tags = dict(media.tags if tags is None else tags); self.output_stem = None
        self.pixmap = QPixmap() if pixmap is None else QPixmap(pixmap)
        if pixmap is None: self.pixmap.loadFromData(media.preview)
        layout = QVBoxLayout(self); layout.setContentsMargins(10, 8, 10, 8); layout.setSpacing(6)
        top = QHBoxLayout(); layout.addLayout(top)
        self.checkbox = QCheckBox('Ausgewählt'); self.checkbox.setAccessibleName(f'Datei auswählen: {media.path.name}'); self.checkbox.setChecked(False); self.checkbox.toggled.connect(self.selection_style)
        top.addWidget(self.checkbox); top.addStretch(); top.addWidget(named_label('MP3' if dest else 'MP4', 'imageFormat'))
        if dest: self.checkbox.hide()
        else: self.setCursor(Qt.CursorShape.PointingHandCursor)
        body = QHBoxLayout(); body.setSpacing(12); layout.addLayout(body)
        art = label(); art.setObjectName('imagePreview'); art.setAlignment(Qt.AlignmentFlag.AlignCenter); art.setFixedSize(94,94)
        art.setPixmap(self.pixmap.scaled(QSize(92,92), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)); body.addWidget(art, 0, Qt.AlignmentFlag.AlignTop)
        details = QVBoxLayout(); details.setSpacing(4); body.addLayout(details,1)
        self.name = named_label('', 'imageName'); details.addWidget(self.name)
        self.details = named_label('', 'mpMuted'); details.addWidget(self.details)
        self.status = named_label('Konvertiert' if dest else 'Bereit', 'mpCardStatus'); details.addWidget(self.status)
        details.addStretch()
        self.progress = QProgressBar(); self.progress.setRange(0,100); self.progress.setValue(100 if dest else 0); layout.addWidget(self.progress)
        self.refresh()
        if dest is None:
            for child in self.findChildren(QWidget):
                if child is not self.checkbox: child.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def mousePressEvent(self,event):
        if self.dest is None and event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.media.path); event.accept(); return
        super().mousePressEvent(event)

    def selection_style(self,checked):
        if self.dest is not None: return
        if self.property('selected') != checked:
            self.setProperty('selected',checked); self.style().unpolish(self); self.style().polish(self); self.update()

    def refresh(self):
        dest = self.dest
        name=dest.name if dest else self.media.path.name + '\n→ ' + (self.output_stem or default_stem(self.tags,self.media.path)) + '.mp3'
        if self.name.text()!=name: self.name.setText(name)
        self.name.setToolTip(str(dest or self.media.path))
        try: size = readable_size(dest.stat().st_size if dest else self.media.size)
        except OSError: size = 'Nicht verfügbar'
        details=f"Interpret: {self.tags.get('artist','—')}\nTitel: {self.tags.get('title','—')}\nDateigröße: {size}"
        if self.details.text()!=details: self.details.setText(details)


class Cards(QWidget):
    """One card per row: stable placement, no resize-time grid rebuilds."""
    def __init__(self, title, hint, icon):
        super().__init__(); self.setObjectName('mpList'); self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground); self.cards = []
        self.rows = QVBoxLayout(self); self.rows.setContentsMargins(10,10,10,10); self.rows.setSpacing(8)
        self.empty = QWidget(); empty = QVBoxLayout(self.empty); empty.setContentsMargins(12,16,12,16); empty.setSpacing(8)
        empty.addStretch(); mark = label(); mark.setAlignment(Qt.AlignmentFlag.AlignCenter); mark.setPixmap(vector_icon(icon,40).pixmap(40,40)); empty.addWidget(mark)
        for text, name in ((title,'mpEmptyTitle'),(hint,'mpMuted')):
            item = named_label(text,name); item.setAlignment(Qt.AlignmentFlag.AlignCenter); empty.addWidget(item)
        empty.addStretch(); self.rows.addWidget(self.empty,1); self.rows.addStretch(0)

    def append(self, card):
        self.cards.append(card); self.empty.hide(); self.rows.insertWidget(self.rows.count()-1,card)
        self.rows.setStretch(self.rows.count()-1,1)

    def remove_many(self, cards):
        removed = set(cards)
        self.setUpdatesEnabled(False)
        try:
            for i in range(len(self.cards)-1,-1,-1):
                card=self.cards[i]
                if card in removed:
                    item=self.rows.takeAt(i+1); card.hide(); card.deleteLater(); del item
            self.cards = [card for card in self.cards if card not in removed]
            self.empty.setVisible(not self.cards)
            self.rows.setStretch(self.rows.count()-1,1 if self.cards else 0)
        finally: self.setUpdatesEnabled(True)

    def clear(self): self.remove_many(self.cards)


class ImportScroll(QScrollArea):
    """Forward local-file drops from the scroll viewport to the converter."""
    def __init__(self, page):
        super().__init__(); self.page=page; self.setAcceptDrops(True); self.viewport().setAcceptDrops(True)

    def dragEnterEvent(self,event): self.page.dragEnterEvent(event)
    def dragMoveEvent(self,event): self.page.dragEnterEvent(event)
    def dropEvent(self,event): self.page.dropEvent(event)


def scroll_cards(layout, title, hint, icon, page=None):
    scroll = ImportScroll(page) if page is not None else QScrollArea(); scroll.setObjectName('mpScroll'); scroll.setWidgetResizable(True); scroll.setMinimumHeight(90)
    cards = Cards(title,hint,icon); scroll.setWidget(cards); layout.addWidget(scroll,1); return cards


class MetadataDialog(QDialog):
    def __init__(self,parent,card):
        super().__init__(parent); self.setObjectName('settingsDialog'); self.setWindowTitle('METADATEN – '+card.media.path.name)
        self.setStyleSheet(NATIVE_TOOL_STYLESHEET); self.resize(650,600); self.fields={}
        layout=QVBoxLayout(self); scroll=QScrollArea(); scroll.setWidgetResizable(True); body=QWidget(); form=QFormLayout(body); scroll.setWidget(body); layout.addWidget(scroll,1)
        names={'artist':'Interpret','title':'Titel','album':'Album','album_artist':'Albuminterpret','date':'Jahr / Datum','genre':'Genre','track':'Track','disc':'Disc','composer':'Komponist','comment':'Kommentar','copyright':'Copyright','lyrics':'Liedtext','language':'Sprache'}
        for key in dict.fromkeys((*FIELDS,*card.tags)):
            field=QLineEdit(card.tags.get(key,'')); self.fields[key]=field; form.addRow(names.get(key,key),field)
        bar(layout,button('SPEICHERN',self.accept),button('ABBRECHEN',self.reject))
    def values(self): return {k:v.text() for k,v in self.fields.items() if v.text()}


class RenameDialog(QDialog):
    def __init__(self, page, paths):
        super().__init__(page); self.setObjectName('settingsDialog'); self.setWindowTitle('UMBENENNEN – Musiktitel')
        self.setStyleSheet(CONVERTER_STYLE); area=page.screen().availableGeometry(); self.resize(min(750,area.width()),min(600,area.height())); self.fields = {}; self.changes = {}
        root = QVBoxLayout(self)
        root.addWidget(label('Dateinamen ohne Endung eingeben: Interpret - Titel, Interpret-Titel oder freier Titel. Punkte und Emojis sind erlaubt. Ohne Trennstrich bleibt der bisherige Interpret erhalten. Originaldateien bleiben unverändert.'))
        scroll = QScrollArea(); scroll.setWidgetResizable(True); body = QWidget(); rows = QVBoxLayout(body); scroll.setWidget(body); root.addWidget(scroll,1)
        for path in paths:
            card = page.cards[path]; row = QHBoxLayout(); rows.addLayout(row)
            preview = label(); preview.setFixedSize(100,76); preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
            preview.setPixmap(card.pixmap.scaled(QSize(96,72), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)); row.addWidget(preview)
            field = QLineEdit(card.output_stem or default_stem(card.tags,path)); field.setMaxLength(200); field.setAccessibleName(path.name)
            row.addWidget(field,1); row.addWidget(label('.mp3')); self.fields[path] = field
        rows.addStretch()
        bar(root,button('SPEICHERN',self.save),button('ABBRECHEN',self.reject))

    def save(self):
        try: self.changes = {p: validate_stem(f.text()) for p,f in self.fields.items()}
        except ValueError as exc: QMessageBox.warning(self,'Dateiname',str(exc)); return
        self.accept()


class ConverterPage(NativePage):
    def __init__(self):
        super().__init__(); self.cards={}; self.job=None; self.import_job=None; self.pending_imports=deque(); self.closing=False; self.results_count=0; self.failures=0; self.active_path=None
        self.setStyleSheet(CONVERTER_STYLE); self.setAcceptDrops(True)
        root=QVBoxLayout(self); root.setContentsMargins(0,0,0,0)
        outer=ImportScroll(self); outer.setWidgetResizable(True); root.addWidget(outer)
        content=QWidget(); content.setObjectName('nativeTool'); content.setAttribute(Qt.WidgetAttribute.WA_StyledBackground); layout=QVBoxLayout(content)
        self.heading(layout,'MP4_CONVERTER','MP4 → MP3  |  AUDIO · COVER · ID3-METADATEN','video')

        metrics=QHBoxLayout(); metrics.setSpacing(0); layout.addLayout(metrics)
        self.metrics=[]
        for i,title in enumerate(('MP4-QUELLEN','IN ARBEIT','MP3 FERTIG','FEHLER')):
            tile=QFrame(); tile.setObjectName('mpMetric'); row=QVBoxLayout(tile); row.setContentsMargins(12,7,12,7); row.setSpacing(2)
            row.addWidget(named_label(title,'mpSection')); value=named_label('00','mpAccentNumber' if i in (1,2) else 'mpNumber'); value.setAccessibleName(title); row.addWidget(value); self.metrics.append(value); metrics.addWidget(tile,1)

        controls=QFrame(); controls.setObjectName('mpPanel'); groups=QVBoxLayout(controls); groups.setContentsMargins(8,8,8,8); groups.setSpacing(6); groups.addWidget(named_label('01 / AKTIONEN','mpSection')); layout.addWidget(controls)
        self.actions=[action('DATEIEN IMPORTIEREN','upload',self.files),action('ORDNER IMPORTIEREN','folder',self.folder),action('ALLE AUSWÄHLEN','check',lambda:self.select(True)),action('AUSWAHL AUFHEBEN','uncheck_all',lambda:self.select(False)),action('ENTFERNEN','trash',self.remove,'Ausgewählte MP4 aus der Liste entfernen; Originale bleiben erhalten'),action('UMBENENNEN','rename',self.rename),action('METADATEN','text',self.edit,'Metadaten ausgewählter MP4 bearbeiten'),action('MP4_TO_MP3','audio',self.convert,'Ausgewählte MP4-Dateien konvertieren')]
        self.cancel_button=action('ABBRECHEN','stop',self.cancel)
        self.output_button=action('ZIELORDNER ÖFFNEN','folder',self.open_folder)
        self.result_button=action('MP3-FENSTER','dock_out',self.show_results)
        self.action_groups=QBoxLayout(QBoxLayout.Direction.LeftToRight); self.action_groups.setSpacing(8); groups.addLayout(self.action_groups)
        for title,items in (('IMPORT',self.actions[:2]),('BEARBEITEN',self.actions[5:7]),('KONVERTIEREN',(self.actions[7],self.cancel_button))):
            group=QFrame(); group.setObjectName('mpPanel'); column=QVBoxLayout(group); column.setContentsMargins(8,6,8,6); column.setSpacing(5); column.addWidget(named_label(title,'mpSection')); bar(column,*items); column.addStretch(); self.action_groups.addWidget(group,1)
        self.actions[7].setMinimumHeight(42); self.cancel_button.setMinimumHeight(42); font=self.actions[7].font(); font.setBold(True); self.actions[7].setFont(font); self.actions[7].setMinimumWidth(self.actions[7].fontMetrics().horizontalAdvance(self.actions[7].text())+52)
        self.status=status_label('MP4-Dateien oder Ordner importieren.'); policy=self.status.sizePolicy(); policy.setHorizontalPolicy(QSizePolicy.Policy.Ignored); policy.setHeightForWidth(True); self.status.setSizePolicy(policy); layout.addWidget(self.status)

        self.splitter=QSplitter(Qt.Orientation.Horizontal); self.splitter.setChildrenCollapsible(False); self.splitter.setOpaqueResize(False); layout.addWidget(self.splitter,1)
        source=QFrame(); source.setObjectName('mpPanel'); source_layout=QVBoxLayout(source); source_layout.setContentsMargins(0,0,0,0); source_layout.setSpacing(0)
        header=band(source_layout,'02 / INPUT','MP4-Warteschlange')
        self.clear_source=action('LISTE LEEREN','trash',self.clear_sources,'Entfernt nur Listeneinträge, keine Originaldateien')
        bar(header,*self.actions[2:5],self.clear_source)
        self.selection_info=named_label('0 ausgewählt','mpMuted'); header.addWidget(self.selection_info)
        self.collection=scroll_cards(source_layout,'Keine MP4-Dateien ausgewählt','MP4-Dateien oder Ordner hier ablegen – auch während der Konvertierung. Karte anklicken oder per Checkbox auswählen.','upload',self)
        output=QFrame(); output.setObjectName('mpPanel'); output_layout=QVBoxLayout(output); output_layout.setContentsMargins(0,0,0,0); output_layout.setSpacing(0)
        header=band(output_layout,'03 / OUTPUT','Konvertierte MP3')
        self.clear_output=action('LISTE LEEREN','trash',self.clear_results,'Entfernt nur die Anzeige, keine gespeicherten MP3-Dateien')
        bar(header,self.output_button,self.result_button,self.clear_output)
        target=band(output_layout,'GEMEINSAMER ZIELORDNER')
        try: destination=str(self.output_folder())
        except ValueError: destination='Desktop / ExTREME_MP3 (Desktop nicht verfügbar)'
        self.destination=named_label(destination,'mpMuted'); target.addWidget(self.destination)
        self.result_cards=scroll_cards(output_layout,'Keine MP3-Dateien vorhanden','Fertige Dateien erscheinen hier mit Cover, Interpret und Titel.','audio')
        for panel in (source,output): self.splitter.addWidget(panel)
        self.splitter.setStretchFactor(0,1); self.splitter.setStretchFactor(1,1); self.splitter.setMinimumHeight(320)
        outer.setWidget(content)

        self.results=QDialog(self); self.results.setObjectName('nativeTool'); self.results.setStyleSheet(CONVERTER_STYLE); self.results.setAttribute(Qt.WidgetAttribute.WA_StyledBackground); self.results.setWindowTitle('ExTREME_MP3 – Konvertierte Dateien'); self.results.setWindowIcon(QIcon(str(LOGOS/'Logo_2.ico'))); self.results.resize(900,650)
        result_layout=QVBoxLayout(self.results); header=band(result_layout,'03 / OUTPUT','Konvertierte MP3'); bar(header,action('ZIELORDNER ÖFFNEN','folder',self.open_folder),action('SCHLIESSEN','close',self.results.hide)); self.dialog_cards=scroll_cards(result_layout,'Keine MP3-Dateien vorhanden','Konvertierte Dateien erscheinen hier.','audio')
        self.refresh()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if not hasattr(self,'splitter'): return
        narrow=event.size().width()<1000
        orientation=Qt.Orientation.Vertical if narrow else Qt.Orientation.Horizontal
        if self.splitter.orientation()!=orientation:
            self.splitter.setOrientation(orientation); self.splitter.setMinimumHeight(620 if narrow else 320); self.splitter.setSizes([1,1])
        direction=QBoxLayout.Direction.TopToBottom if narrow else QBoxLayout.Direction.LeftToRight
        if self.action_groups.direction()!=direction: self.action_groups.setDirection(direction)

    def update_metrics(self):
        for field,value in zip(self.metrics,(len(self.cards),int(self.active_path is not None),self.results_count,self.failures)):
            text=f'{value:02d}'
            if field.text()!=text: field.setText(text)

    def output_folder(self):
        desktop=QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DesktopLocation)
        if not desktop: raise ValueError('Desktop-Verzeichnis nicht gefunden.')
        return Path(desktop)/'ExTREME_MP3'
    def open_folder(self):
        try:
            folder=self.output_folder(); folder.mkdir(parents=True,exist_ok=True)
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder))): raise ValueError('Ausgabeordner konnte nicht geöffnet werden.')
        except Exception as exc: error(self,exc)
    def show_results(self):
        # Populate only on request; reuse decoded cover pixmaps from the inline cards.
        for card in self.result_cards.cards[len(self.dialog_cards.cards):]:
            self.dialog_cards.append(Card(card.media,card.tags,card.dest,card.pixmap))
        self.results.show(); self.results.raise_(); self.results.activateWindow()
    def selected(self): return [p for p,c in self.cards.items() if c.checkbox.isChecked()]
    def refresh(self,*_):
        if self.closing: return
        idle=self.job is None and self.import_job is None; count=len(self.selected()); selected=bool(count)
        for i,b in enumerate(self.actions):
            b.setEnabled(i<2 or (bool(self.cards) if i<4 else idle and selected))
        self.cancel_button.setEnabled(not idle and any(not j.runner.cancelled.is_set() for j in (self.job,self.import_job) if j))
        self.clear_source.setEnabled(idle and bool(self.cards)); self.clear_output.setEnabled(idle and bool(self.results_count)); self.result_button.setEnabled(bool(self.results_count))
        suffix=' · Import läuft' if self.import_job else ''
        self.selection_info.setText(f'{count} von {len(self.cards)} ausgewählt'+suffix); self.update_metrics()
    def select(self,checked):
        for c in self.cards.values():
            c.checkbox.blockSignals(True); c.checkbox.setChecked(checked); c.checkbox.blockSignals(False); c.selection_style(checked)
        self.refresh()
    @Slot(object)
    def select_card(self,path):
        for p,c in self.cards.items():
            checked=p==path
            if c.checkbox.isChecked()!=checked:
                c.checkbox.blockSignals(True); c.checkbox.setChecked(checked); c.checkbox.blockSignals(False); c.selection_style(checked)
        self.refresh()
    def files(self):
        files,_=QFileDialog.getOpenFileNames(self,'MP4-Dateien auswählen','','MP4 (*.mp4 *.MP4)'); self.load(files)
    def folder(self):
        folder=QFileDialog.getExistingDirectory(self,'MP4-Ordner auswählen'); self.load([folder] if folder else [])
    def dragEnterEvent(self,event):
        if not self.closing and event.mimeData().hasUrls() and any(u.isLocalFile() for u in event.mimeData().urls()):
            if event.possibleActions() & Qt.DropAction.CopyAction: event.setDropAction(Qt.DropAction.CopyAction); event.accept()
            else: event.ignore()
        else: event.ignore()
    def dropEvent(self,event):
        paths=[u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()] if event.mimeData().hasUrls() else []
        if not self.closing and paths and event.possibleActions() & Qt.DropAction.CopyAction:
            self.load(paths); event.setDropAction(Qt.DropAction.CopyAction); event.accept()
        else: event.ignore()
    def load(self,paths):
        if not paths or self.closing: return
        if self.job is None and self.import_job is None: self.failures=0
        self.pending_imports.extend(paths)
        self.start_import()
    def start_import(self):
        if self.closing or self.import_job is not None or not self.pending_imports: return
        paths=list(self.pending_imports); self.pending_imports.clear()
        try: job=Job(self,paths=paths,known=self.cards)
        except Exception as exc: error(self,exc); self.refresh(); return
        self.import_job=job
        job.loaded.connect(self.loaded); job.failed.connect(self.import_failed); job.notice.connect(self.notice); job.finished.connect(self.import_finished)
        self.status.setText('MP4-Import läuft …'); self.refresh(); job.start()
    def start(self,**kwargs):
        if self.job is not None or self.import_job is not None or self.closing: return
        try: job=Job(self,**kwargs)
        except Exception as exc: error(self,exc); return
        self.job=job; self.failures=0; job.failed.connect(self.failed); job.progress.connect(self.progress); job.result.connect(self.result); job.notice.connect(self.notice); job.finished.connect(self.finished)
        self.status.setText('Konvertierung läuft …'); self.refresh(); job.start()
    @Slot(object)
    def loaded(self,media):
        if self.closing or media.path in self.cards: return
        card=Card(media); card.checkbox.toggled.connect(self.refresh); card.clicked.connect(self.select_card)
        self.cards[media.path]=card; self.collection.append(card)
        self.status.setText(f'{len(self.cards)} MP4-Dateien geladen.'); self.selection_info.setText(f'{len(self.cards)} MP4 · Import läuft'); self.update_metrics()
        if len(self.cards)==1: self.refresh()
    @Slot()
    def import_finished(self):
        job=self.import_job; self.import_job=None
        if job: job.deleteLater()
        if self.closing: return
        self.start_import()
        if self.import_job is None:
            if job and job.runner.cancelled.is_set(): self.status.setText('Import abgebrochen; geladene Dateien bleiben erhalten.')
            else: self.summary()
        self.refresh()
    @Slot(str)
    def notice(self,message):
        job=self.sender()
        if not (isinstance(job,Job) and job.runner.cancelled.is_set()): self.failures+=1
        self.status.setText(message); self.update_metrics()
    @Slot(object,str)
    def import_failed(self,path,message):
        self.failures+=1; self.status.setText(f'Importfehler: {path.name}: {message}'); self.update_metrics()
    @Slot(object,str)
    def failed(self,path,message):
        self.failures+=1; card=self.cards.get(path)
        if card:
            card.status.setText('Fehler: '+message); card.progress.setRange(0,100)
        self.active_path=None; self.status.setText(f'Fehler: {path.name}: {message}'); self.update_metrics()
    @Slot(object,int)
    def progress(self,path,value):
        card=self.cards[path]; text='Konvertiert' if value==100 else 'Konvertierung läuft …'
        if card.status.text()!=text: card.status.setText(text)
        self.active_path=None if value==100 else path; self.update_metrics()
        if value==0 and not card.media.duration:
            if card.progress.maximum()!=0: card.progress.setRange(0,0)
        else:
            if card.progress.maximum()!=100: card.progress.setRange(0,100)
            if card.progress.value()!=value: card.progress.setValue(value)
    @Slot(object,object,object)
    def result(self,media,tags,dest):
        self.results_count+=1; self.active_path=None
        card=Card(media,tags,dest,self.cards[media.path].pixmap); self.result_cards.append(card)
        if self.results.isVisible():
            for pending in self.result_cards.cards[len(self.dialog_cards.cards):]:
                self.dialog_cards.append(Card(pending.media,pending.tags,pending.dest,pending.pixmap))
        self.status.setText(f'{self.results_count} MP3-Dateien erstellt.'); self.result_button.setEnabled(True); self.update_metrics()
    def summary(self):
        if self.job is not None or self.import_job is not None: return
        if self.failures: self.status.setText(self.status.text()+f' · {self.failures} Fehler')
        else: self.status.setText(f'{len(self.cards)} MP4 geladen · {self.results_count} MP3 erstellt.')
    @Slot()
    def finished(self):
        job=self.job; self.job=None
        cancelled=bool(job and job.runner.cancelled.is_set())
        if self.active_path in self.cards:
            card=self.cards[self.active_path]; card.status.setText('Abgebrochen' if cancelled else 'Fehler: Vorgang beendet'); card.progress.setRange(0,100)
        self.active_path=None
        if job: job.deleteLater()
        if cancelled: self.status.setText('Abgebrochen; fertige Dateien bleiben erhalten.')
        else: self.summary()
        self.refresh()
    def remove(self):
        if self.job is not None or self.import_job is not None: return
        self.collection.remove_many([self.cards.pop(path) for path in self.selected()]); self.refresh()
    def clear_sources(self):
        if self.job is not None or self.import_job is not None: return
        self.collection.clear(); self.cards.clear(); self.status.setText('MP4-Warteschlange geleert. Originaldateien bleiben erhalten.'); self.refresh()
    def clear_results(self):
        if self.job is not None or self.import_job is not None: return
        self.result_cards.clear(); self.dialog_cards.clear(); self.results_count=0; self.status.setText('MP3-Liste geleert. Gespeicherte Dateien bleiben erhalten.'); self.refresh()
    def rename(self):
        if self.job is not None or self.import_job is not None: return
        paths=self.selected()
        if not paths: return
        originals={p:(self.cards[p].output_stem,dict(self.cards[p].tags)) for p in paths}
        dialog=RenameDialog(self,paths)
        def preview(path,stem):
            original_stem,original_tags=originals[path]
            card=self.cards[path]
            if stem == (original_stem or default_stem(original_tags,path)):
                card.output_stem=original_stem; card.tags=dict(original_tags)
            else:
                try: tags=renamed_tags(original_tags,stem)
                except ValueError: return
                card.output_stem=stem; card.tags=tags
            card.refresh()
        for p,field in dialog.fields.items():
            field.textChanged.connect(lambda text,path=p: preview(path,text))
        if dialog.exec():
            for p,stem in dialog.changes.items(): preview(p,stem)
        else:
            for p,(stem,tags) in originals.items():
                self.cards[p].output_stem=stem; self.cards[p].tags=tags; self.cards[p].refresh()
    def edit(self):
        if self.job is not None or self.import_job is not None: return
        for path in self.selected():
            card=self.cards[path]; dialog=MetadataDialog(self,card)
            if not dialog.exec(): break
            card.tags=dialog.values(); card.refresh()
    def convert(self):
        if self.job is not None or self.import_job is not None: return
        tasks=[(self.cards[p].media,dict(self.cards[p].tags),self.cards[p].output_stem or default_stem(self.cards[p].tags,p)) for p in self.selected()]
        if not tasks: return
        try: folder=self.output_folder()
        except Exception as exc: error(self,exc); return
        self.start(tasks=tasks,folder=folder)
    def cancel(self):
        self.pending_imports.clear()
        for job in (self.job,self.import_job):
            if job: job.runner.cancel()
        self.cancel_button.setEnabled(False)
    def stop_tasks(self):
        self.closing=True; self.cancel()
        for job in (self.job,self.import_job):
            if job: job.wait()
        self.results.close()
