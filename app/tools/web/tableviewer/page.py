import random
from pathlib import Path
from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex, QTimer
from PySide6.QtWidgets import QWidget, QVBoxLayout, QTableView, QFileDialog, QComboBox, QSpinBox, QLineEdit, QDialog, QCheckBox, QPlainTextEdit, QMessageBox, QScrollArea, QHeaderView
from ..widgets import NativePage, label, button, bar, error, status_label, style_view
from .logic import parse_content
from ..wrapped import WrappedHeader, WrappedDelegate
from PySide6.QtGui import QTextOption


class Model(QAbstractTableModel):
    def __init__(self, owner):
        super().__init__(owner); self.owner = owner
    def rowCount(self, parent=QModelIndex()):
        o=self.owner; return 0 if parent.isValid() else max(0,min(o.size(),len(o.rows)-o.start()))
    def columnCount(self, parent=QModelIndex()): return 0 if parent.isValid() else len(self.owner.headers)
    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if index.isValid() and role == Qt.ItemDataRole.DisplayRole: return self.owner.rows[self.owner.start()+index.row()][index.column()]
    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole: return self.owner.headers[section] if orientation==Qt.Orientation.Horizontal else self.owner.start()+section+1


class TableViewerPage(NativePage):
    def __init__(self):
        super().__init__(); self.rows=[]; self.headers=[]; self.page=1; self.page_size=100; self.name=''; self.delimiter='-'; self.setAcceptDrops(True)
        layout=QVBoxLayout(self); self.heading(layout,"TABLEVIEWER","CSV / TXT · Datensätze durchsuchen und navigieren", "table"); self.meta=status_label(); self.per=QComboBox(); self.per.addItems(['25','50','100','250','500']); self.per.setCurrentText('100')
        self.query=QLineEdit(); self.query.setPlaceholderText('Datensatz suchen'); self.goto=QSpinBox(); self.goto.setRange(1,1)
        bar(layout,button('CSV / TXT öffnen',self.open),button('Spalten',self.columns),label('Pro Seite'),self.per,self.query,button('Suchen',self.search))
        layout.addWidget(self.meta); self.table=QTableView(); self.model=Model(self); self.table.setModel(self.model); style_view(self.table); self.table.setWordWrap(True); self.table.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.table.setHorizontalHeader(WrappedHeader(self.table)); self.table.setItemDelegate(WrappedDelegate(self.table))
        self.table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.table.setVerticalScrollMode(QTableView.ScrollMode.ScrollPerPixel)
        self.table.verticalHeader().setResizeContentsPrecision(-1); self.table.verticalHeader().setDefaultSectionSize(34); self.table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        self.row_timer=QTimer(self); self.row_timer.setSingleShot(True); self.row_timer.timeout.connect(self.fit_rows)
        self.table.horizontalHeader().sectionResized.connect(self.schedule_fit)
        self.model.modelReset.connect(self.schedule_fit); layout.addWidget(self.table,1)
        bar(layout,button('Erste',lambda:self.show_page(1)),button('Zurück',lambda:self.show_page(self.page-1)),button('Weiter',lambda:self.show_page(self.page+1)),button('Letzte',lambda:self.show_page(self.pages())),button('Zufall',lambda:self.show_page(random.randint(1,self.pages()))),self.goto,button('Gehe zu',lambda:self.show_page(self.goto.value())),button('Oben',self.table.scrollToTop),button('Unten',self.table.scrollToBottom))
        self.per.currentTextChanged.connect(self.change_page_size); self.query.returnPressed.connect(self.search); self.show_page(1,True)
    def schedule_fit(self,*_):
        self.table.horizontalHeader().schedule(); self.row_timer.start(35)
    def fit_rows(self):
        self.row_timer.stop(); self.table.resizeRowsToContents()
    def stop_tasks(self):
        self.row_timer.stop(); self.table.horizontalHeader()._timer.stop()
    def change_page_size(self,value):
        self.model.beginResetModel(); self.page_size=int(value); self.page=1; self.model.endResetModel(); self.refresh(); self.table.scrollToTop()
    def size(self): return self.page_size
    def start(self): return (self.page-1)*self.size()
    def pages(self): return max(1,(len(self.rows)+self.size()-1)//self.size())
    def refresh(self):
        self.goto.setMaximum(self.pages()); self.goto.setValue(self.page)
        self.meta.setText(f'{self.name} | Trennzeichen: {self.delimiter} | Datensätze: {len(self.rows)} | Spalten: {len(self.headers)} | Seite {self.page}/{self.pages()}')
    def show_page(self, page, force=False):
        page=max(1,min(page,self.pages()))
        if force or page!=self.page:
            self.model.beginResetModel(); self.page=page; self.model.endResetModel()
        self.refresh(); self.table.scrollToTop()
    def open(self):
        path,_=QFileDialog.getOpenFileName(self,'Datei öffnen','','Tabellen (*.csv *.txt)',options=QFileDialog.Option.DontUseNativeDialog)
        if path: self.load(path)
    def load(self,path):
        try: headers,rows,delim=parse_content(Path(path).read_text(encoding='utf-8-sig',errors='replace'))
        except Exception as exc: error(self,exc); return
        self.model.beginResetModel(); self.headers,self.rows,self.delimiter=headers,rows,delim; self.name=Path(path).name; self.page=1; self.model.endResetModel()
        for i in range(len(headers)): self.table.setColumnHidden(i,False)
        self.refresh(); self.schedule_fit(); self.table.scrollToTop()
    def dragEnterEvent(self,event):
        if any(u.isLocalFile() and Path(u.toLocalFile()).suffix.lower() in ('.csv','.txt') for u in event.mimeData().urls()): event.acceptProposedAction()
    def dropEvent(self,event):
        for u in event.mimeData().urls():
            if u.isLocalFile() and Path(u.toLocalFile()).suffix.lower() in ('.csv','.txt'): self.load(u.toLocalFile()); event.acceptProposedAction(); break
    def columns(self):
        dialog=QDialog(self); dialog.setWindowTitle('Spalten'); layout=QVBoxLayout(dialog); scroll=QScrollArea(); scroll.setWidgetResizable(True); body=QWidget(); col=QVBoxLayout(body); scroll.setWidget(body); layout.addWidget(scroll)
        for i,h in enumerate(self.headers):
            check=QCheckBox(h); check.setChecked(not self.table.isColumnHidden(i)); check.toggled.connect(lambda visible,i=i:self.set_column_visible(i,visible)); col.addWidget(check)
        layout.addWidget(button('Schließen',dialog.accept)); dialog.exec()
    def set_column_visible(self,i,visible):
        self.table.setColumnHidden(i,not visible); self.schedule_fit()
    def search(self):
        q=self.query.text().lower()
        if not q: return
        for i,row in enumerate(self.rows):
            if q in ' '.join(row).lower():
                dialog=QDialog(self); dialog.setWindowTitle(f'Treffer: Zeile {i+1}'); layout=QVBoxLayout(dialog); text=QPlainTextEdit('\n'.join(f'{h}: {v}' for h,v in zip(self.headers,row))); text.setReadOnly(True); text.setWordWrapMode(QTextOption.WrapMode.WrapAnywhere); layout.addWidget(text)
                bar(layout,button('Zum Datensatz springen',dialog.accept),button('Schließen',dialog.reject))
                if dialog.exec():
                    self.show_page(i//self.size()+1); self.fit_rows(); self.table.selectRow(i%self.size())
                    first=next((c for c in range(len(self.headers)) if not self.table.isColumnHidden(c)),None)
                    if first is not None: self.table.scrollTo(self.model.index(i%self.size(),first))
                return
        QMessageBox.information(self,'Suche','Kein Treffer gefunden.')
