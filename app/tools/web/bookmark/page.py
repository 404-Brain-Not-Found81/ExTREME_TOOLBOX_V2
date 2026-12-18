from copy import deepcopy
import base64
import binascii
from pathlib import Path
from PySide6.QtCore import Qt, QUrl, QBuffer, QByteArray, QIODevice, QSize
from PySide6.QtGui import QColor,QBrush,QShortcut,QKeySequence,QIcon,QPixmap,QDesktopServices,QImageReader
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QTreeWidget,QTreeWidgetItem,QAbstractItemView,QFileDialog,QInputDialog,QMessageBox,QSplitter,QMenu
from ..widgets import NativePage, label,button,bar,error,status_label,style_view,vector_icon
from .backend.bookmarks.parser import parse_bookmarks
from .backend.bookmarks.exporter import export_bookmarks

from app.config import LOGOS

ROLE=Qt.ItemDataRole.UserRole

def file_paths(event):
    return [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile() and Path(u.toLocalFile()).suffix.lower() in (".html", ".htm")]

def bookmark_icon(node, fallback):
    attrs=node.get('attrs',{})
    formats={'data:image/png;base64':b'png','data:image/jpeg;base64':b'jpeg',
             'data:image/gif;base64':b'gif','data:image/jpg;base64':b'jpeg',
             'data:image/ico;base64':b'ico','data:image/x-icon;base64':b'ico',
             'data:image/vnd.microsoft.icon;base64':b'ico','data:image/webp;base64':b'webp'}
    for value in (attrs.get('icon',''),attrs.get('icon_uri','')):
        prefix,sep,payload=value.partition(','); image_format=formats.get(prefix.lower())
        if not sep or not image_format or len(payload)>524288: continue
        try:
            data=base64.b64decode("".join(payload.split()),validate=True)
            buffer=QBuffer(); buffer.setData(QByteArray(data)); buffer.open(QIODevice.OpenModeFlag.ReadOnly)
            reader=QImageReader(buffer,QByteArray(image_format)); reader.setAutoDetectImageFormat(False)
            size=reader.size()
            if not size.isValid() or not (0<size.width()<=4096 and 0<size.height()<=4096): continue
            reader.setScaledSize(size.scaled(QSize(24,24),Qt.AspectRatioMode.KeepAspectRatio))
            image=reader.read()
            if not image.isNull(): return QIcon(QPixmap.fromImage(image))
        except (ValueError,binascii.Error): pass
    return fallback

class FileTree(QTreeWidget):
    def dragEnterEvent(self,event):
        if file_paths(event): event.setDropAction(Qt.DropAction.CopyAction); event.accept()
        else: super().dragEnterEvent(event)
    def dragMoveEvent(self,event):
        if file_paths(event): event.setDropAction(Qt.DropAction.CopyAction); event.accept()
        else: super().dragMoveEvent(event)
    def dropEvent(self,event):
        paths=file_paths(event)
        if paths:
            self.import_files(paths); event.setDropAction(Qt.DropAction.CopyAction); event.accept()
        else: event.ignore()



def item_node(item):
    def metadata(entry):
        node=deepcopy(entry.data(0,ROLE))
        if node['type']!='separator': node['title']=entry.text(0)
        if node['type']=='folder': node['children']=[]
        return node
    root=metadata(item); pending=[(item,root)]
    while pending:
        entry,node=pending.pop()
        if node['type']=='folder':
            for i in range(entry.childCount()):
                child=entry.child(i); value=metadata(child); node['children'].append(value); pending.append((child,value))
    return root


def add_node(parent,node):
    # One presentation resource per import; no calculation cache or URL lookup.
    folder_icon=vector_icon('folder'); fallback=QIcon(str(LOGOS/'Logo_2.ico'))
    def make(data):
        item=QTreeWidgetItem([data.get('title','—'),data.get('url','')]); meta=dict(data); meta.pop('children',None); item.setData(0,ROLE,meta)
        if data['type']=='folder': item.setIcon(0,folder_icon)
        else:
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsDropEnabled)
            if data['type']=='bookmark':
                item.setIcon(0,bookmark_icon(data,fallback)); item.setToolTip(0,item.text(0)); item.setToolTip(1,item.text(1)); item.setForeground(1,QColor('#e6baba'))
        return item
    root=make(node); pending=[(root,node)]
    while pending:
        owner,data=pending.pop(); children=[]
        for child in data.get('children',[]):
            entry=make(child); children.append(entry)
            if child['type']=='folder': pending.append((entry,child))
        if children: owner.addChildren(children)
    if isinstance(parent,QTreeWidget): parent.addTopLevelItem(root)
    else: parent.addChild(root)
    return root


def copy_items(parent,items,index=None):
    """Native deep copy preserves metadata, hierarchy and decoded presentation icons."""
    clones=[item.clone() for item in items]
    if isinstance(parent,QTreeWidget):
        if index is None: parent.addTopLevelItems(clones)
        else: parent.insertTopLevelItems(index,clones)
    else:
        if index is None: parent.addChildren(clones)
        else: parent.insertChildren(index,clones)
    return clones


class TargetTree(FileTree):
    def dropEvent(self,event):
        if file_paths(event):
            super().dropEvent(event); return
        source=event.source()
        if not isinstance(source,FileTree): event.ignore(); return
        target=self.itemAt(event.position().toPoint()); position=self.dropIndicatorPosition(); parent=None; index=self.topLevelItemCount()
        if target:
            if position==QAbstractItemView.DropIndicatorPosition.OnItem and target.data(0,ROLE)['type']=='folder': parent=target; index=target.childCount()
            else:
                parent=target.parent(); index=(parent.indexOfChild(target) if parent else self.indexOfTopLevelItem(target))+(position!=QAbstractItemView.DropIndicatorPosition.AboveItem)
        items=source.selectedItems()
        if not items: return
        item=items[0]; ancestor=parent
        while ancestor:
            if ancestor is item: event.ignore(); return
            ancestor=ancestor.parent()
        if source is self:
            if target is item: event.ignore(); return
            old=item.parent(); old_index=old.indexOfChild(item) if old else self.indexOfTopLevelItem(item)
            if old is parent and old_index<index: index-=1
            moved=old.takeChild(old_index) if old else self.takeTopLevelItem(old_index)
        else:
            node=item.data(0,ROLE)
            if node.get('source'):
                copy_items(parent if parent is not None else self,(item.child(i) for i in range(item.childCount())),index)
                self.window_changed(); event.setDropAction(Qt.DropAction.CopyAction); event.accept(); return
            moved=copy_items(parent if parent is not None else self,[item],index)[0]; self.setCurrentItem(moved); self.window_changed(); event.setDropAction(Qt.DropAction.CopyAction); event.accept(); return
        if parent: parent.insertChild(index,moved)
        else: self.insertTopLevelItem(index,moved)
        self.setCurrentItem(moved); self.window_changed(); event.setDropAction(Qt.DropAction.CopyAction); event.accept()


class BookmarkPage(NativePage):
    def __init__(self):
        super().__init__(); layout=QVBoxLayout(self); self.heading(layout,"BOOKMARK MANAGER","Browser-Lesezeichen · Import, Organisation und Export", "bookmark"); self.setAcceptDrops(True); self.status=status_label(); bar(layout,button('Bookmark-Dateien importieren',self.open),button('Alle übernehmen',self.all),button('Übernehmen',self.take),button('HTML exportieren',self.export)); layout.addWidget(self.status); hint=status_label("HTML / HTM-Dateien hier oder in eine der Listen ziehen · Doppelklick öffnet Weblink"); layout.addWidget(hint)
        split=QSplitter(); self.split=split; layout.addWidget(split,1); self.source=FileTree(); self.target=TargetTree(); self.target.window_changed=self.duplicates
        for tree,title in ((self.source,'Importierte Quellen'),(self.target,'Zielstruktur')):
            tree.setHeaderLabels([title,'Link']); tree.setUniformRowHeights(True); style_view(tree); tree.setDragEnabled(True); tree.setDefaultDropAction(Qt.DropAction.CopyAction); tree.import_files=self.import_files; tree.itemDoubleClicked.connect(self.open_link); split.addWidget(tree)
        self.source.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop); self.source.setAcceptDrops(True); self.source.viewport().setAcceptDrops(True); self.target.viewport().setAcceptDrops(True); self.target.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop); self.target.setAcceptDrops(True); self.target.setDropIndicatorShown(True); self.source.setDropIndicatorShown(False); self.source.header().resizeSection(0,260); self.target.header().resizeSection(0,260)
        bar(layout,button('Hauptebene wählen',lambda:self.target.setCurrentItem(None)),button('Neuer Ordner',self.folder),button('Unterordner',self.folder),button('Umbenennen',self.rename),button('Verschieben',self.move),button('Löschen',self.remove)); self.target.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu); self.target.customContextMenuRequested.connect(self.menu); self.shortcut=QShortcut(QKeySequence('Ctrl+Y'),self.target); self.shortcut.activated.connect(self.rename); self.duplicates()
    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,"split"):
            direction=Qt.Orientation.Horizontal if self.width()>=900 else Qt.Orientation.Vertical
            if self.split.orientation()!=direction: self.split.setOrientation(direction)
    def destination(self):
        item=self.target.currentItem()
        return item if item and item.data(0,ROLE)['type']=='folder' else None
    def open(self):
        paths,_=QFileDialog.getOpenFileNames(self,'Bookmark-Dateien','','Bookmarks (*.html *.htm)',options=QFileDialog.Option.DontUseNativeDialog)
        self.import_files(paths)
    def import_files(self,paths):
        self.source.setUpdatesEnabled(False)
        try:
            for path in paths:
                try: self.load_file(path)
                except Exception as exc: error(self,exc)
        finally: self.source.setUpdatesEnabled(True)
        self.duplicates()
    def dragEnterEvent(self,event):
        if file_paths(event): event.setDropAction(Qt.DropAction.CopyAction); event.accept()
        else: event.ignore()
    def dragMoveEvent(self,event):
        if file_paths(event): event.setDropAction(Qt.DropAction.CopyAction); event.accept()
        else: event.ignore()
    def dropEvent(self,event):
        paths=file_paths(event)
        if paths: self.import_files(paths); event.setDropAction(Qt.DropAction.CopyAction); event.accept()
        else: event.ignore()
    def open_link(self,item,column):
        if item.data(0,ROLE)["type"] != "bookmark": return
        url=QUrl(item.text(1))
        if url.isValid() and url.scheme().lower() in ("http","https") and url.host():
            if not QDesktopServices.openUrl(url): error(self,"Link konnte nicht geöffnet werden.")
        else: error(self,"Nur HTTP- und HTTPS-Weblinks werden direkt geöffnet.")
    def load_file(self,path):
        nodes=parse_bookmarks(Path(path).read_bytes()); root=add_node(self.source,dict(type='folder',title=Path(path).name,children=nodes,source=True)); root.setExpanded(True)
    def take(self):
        item=self.source.currentItem(); parent=self.destination()
        if parent is None: parent=self.target
        if item:
            if item.data(0,ROLE).get('source'):
                copy_items(parent,(item.child(i) for i in range(item.childCount())))
            else: copy_items(parent,[item])
            self.duplicates()
    def all(self):
        items=(self.source.topLevelItem(i) for i in range(self.source.topLevelItemCount()))
        copy_items(self.target,(root.child(j) for root in items for j in range(root.childCount())))
        self.duplicates()
    def folder(self):
        name,ok=QInputDialog.getText(self,'Ordner','Name:')
        if ok and name.strip(): self.target.setCurrentItem(add_node(self.destination() or self.target,dict(type='folder',title=name.strip(),children=[]))); self.duplicates()
    def rename(self):
        item=self.target.currentItem()
        if item and item.data(0,ROLE)['type']!='separator':
            name,ok=QInputDialog.getText(self,'Umbenennen','Name:',text=item.text(0))
            if ok and name.strip():
                item.setText(0,name.strip())
                if item.data(0,ROLE)['type']=='bookmark': item.setToolTip(0,name.strip())
    def remove(self):
        item=self.target.currentItem()
        if item and QMessageBox.question(self,'Löschen',f'{item.text(0)} löschen?')==QMessageBox.StandardButton.Yes:
            parent=item.parent(); parent.takeChild(parent.indexOfChild(item)) if parent else self.target.takeTopLevelItem(self.target.indexOfTopLevelItem(item)); self.duplicates()
    def walk(self):
        stack=[self.target.topLevelItem(i) for i in reversed(range(self.target.topLevelItemCount()))]
        while stack:
            item=stack.pop(); yield item; stack.extend(item.child(i) for i in reversed(range(item.childCount())))
    def move(self):
        item=self.target.currentItem()
        if not item: return
        options=[('Hauptebene',None)]
        for folder in self.walk():
            if folder.data(0,ROLE)['type']!='folder': continue
            ancestor=folder; names=[]; valid=True
            while ancestor:
                if ancestor is item: valid=False; break
                names.append(ancestor.text(0)); ancestor=ancestor.parent()
            if valid: options.append((' / '.join(reversed(names)),folder))
        labels=[f'{i+1}: {name}' for i,(name,_) in enumerate(options)]; selected,ok=QInputDialog.getItem(self,'Verschieben','Zielordner:',labels,0,False)
        if ok:
            parent=options[labels.index(selected)][1]; old=item.parent(); moved=old.takeChild(old.indexOfChild(item)) if old else self.target.takeTopLevelItem(self.target.indexOfTopLevelItem(item)); parent.addChild(moved) if parent else self.target.addTopLevelItem(moved); self.target.setCurrentItem(moved); self.duplicates()
    def menu(self,point):
        item=self.target.itemAt(point)
        if item: self.target.setCurrentItem(item)
        menu=QMenu(self)
        for text,fn in [('Umbenennen',self.rename),('Unterordner',self.folder),('Verschieben',self.move),('Löschen',self.remove)]: menu.addAction(text,fn)
        menu.exec(self.target.viewport().mapToGlobal(point))
    def duplicates(self):
        entries=[]
        for item in self.walk():
            if item.data(0,ROLE)['type']=='bookmark':
                entries.append((item.text(1),item))
        entries.sort(key=lambda entry:entry[0]); count=0
        mark=QBrush(QColor('#752020')); normal=QBrush()
        for i,(url,item) in enumerate(entries):
            duplicate=(i>0 and entries[i-1][0]==url) or (i+1<len(entries) and entries[i+1][0]==url)
            count+=int(duplicate); brush=mark if duplicate else normal
            for column in (0,1):
                if item.background(column)!=brush: item.setBackground(column,brush)
        self.status.setText(f'Importierte Dateien: {self.source.topLevelItemCount()} | Ziel-Lesezeichen: {len(entries)} | Duplikate: {count}')
    def export(self):
        path,_=QFileDialog.getSaveFileName(self,'Bookmark-Datei speichern','LETZ_Bookmarks.html','HTML (*.html *.htm)',options=QFileDialog.Option.DontUseNativeDialog)
        if path:
            try: Path(path).write_bytes(export_bookmarks([item_node(self.target.topLevelItem(i)) for i in range(self.target.topLevelItemCount())])); self.status.setText('Export gespeichert.')
            except Exception as exc: error(self,exc)
