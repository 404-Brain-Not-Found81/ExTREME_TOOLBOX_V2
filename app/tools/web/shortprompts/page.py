from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QTreeWidget,QTreeWidgetItem,QLineEdit,QPlainTextEdit,QInputDialog,QMessageBox,QScrollArea,QSizePolicy,QDialog,QComboBox
from PySide6.QtCore import Qt, QTimer
from ..widgets import NativePage, label,button,bar,copy,error,status_label,style_view,vector_icon
from . import directory
from ..wrapped import WrappedHeader, WrappedDelegate
from PySide6.QtGui import QTextOption


class PromptTree(QTreeWidget):
    """Paint copy controls only for visible rows rather than allocating 847 widgets."""
    def __init__(self, on_copy):
        super().__init__(); self.on_copy = on_copy; self._copy_press = False
        self.setHeaderLabels(['Kategorie / Kurzprompt','Beschreibung'])
        style_view(self); self.setHeader(WrappedHeader(self))
        self.setUniformRowHeights(False); self.setWordWrap(True)
        self.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.setVerticalScrollMode(QTreeWidget.ScrollMode.ScrollPerPixel)
        self.delegate = WrappedDelegate(self,tree=True,copy_column=True); self.setItemDelegate(self.delegate)
        self.fit_timer=QTimer(self); self.fit_timer.setSingleShot(True); self.fit_timer.timeout.connect(self.doItemsLayout)
        self.header().sectionResized.connect(lambda *_: self.fit_timer.start(35))

    def _copy_item(self,event):
        pos=event.position().toPoint(); index=self.indexAt(pos)
        if index.isValid() and self.delegate.has_copy(index) and self.delegate.copy_rect(self.visualRect(index)).contains(pos):
            return self.itemFromIndex(index)
        return None

    def mousePressEvent(self,event):
        self._copy_press = event.button()==Qt.MouseButton.LeftButton and self._copy_item(event) is not None
        if self._copy_press: event.accept(); return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self,event):
        if self._copy_press:
            self._copy_press=False; item=self._copy_item(event)
            if item is not None: self.on_copy(item)
            event.accept(); return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton and self._copy_item(event) is not None:
            self._copy_press=True; event.accept(); return
        super().mouseDoubleClickEvent(event)


class ShortPromptsPage(NativePage):
    def __init__(self):
        super().__init__(); layout=QVBoxLayout(self); self.heading(layout,"SHORT PROMPTS","Kurzprompt-Verzeichnis · Promptgenerator", "prompt"); self.query=QLineEdit(); self.query.setPlaceholderText('Kurzprompts suchen'); self.status=status_label()
        bar(layout,button('Alle öffnen',lambda:self.tree.expandAll()),button('Alle schließen',lambda:self.tree.collapseAll()),button('Prompt hinzufügen',self.add),button('Löschen',self.remove))
        layout.addWidget(self.status)
        content = QHBoxLayout(); content.setSpacing(5); layout.addLayout(content,1)
        self.tree = PromptTree(self.copy_item)
        self.tree.setMinimumWidth(0)
        self.tree.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        content.addWidget(self.tree,4)

        # Ignore the generator's natural width to retain the 80/20 ratio.
        # The scroll area keeps all controls reachable even in very small windows.
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setMinimumWidth(0)
        scroll.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        panel = QWidget(); panel.setObjectName("nativeHeader"); panel.setMinimumWidth(150)
        col = QVBoxLayout(panel); col.setContentsMargins(6,8,6,8)
        col.addWidget(self.query)

        def generator_button(text, callback):
            control = button(text, callback)
            control.setProperty('imageAction',True); control.setProperty('responsiveAction',True)
            control.setMinimumWidth(0); control.setMinimumHeight(80)
            control.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            return control

        col.addWidget(generator_button('Zurücksetzen', self.query.clear))
        title = label('PROMPT\u200bGENERATOR'); title.setObjectName("nativeTitle")
        title.setAccessibleName('PROMPTGENERATOR'); col.addWidget(title)
        col.addWidget(label('Kurzprompts einfügen, kombinieren und ergänzen.'))
        self.generator = QPlainTextEdit()
        self.generator.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        col.addWidget(self.generator,1)
        col.addWidget(generator_button('Vollständigen Prompt kopieren', lambda:copy(self.generator.toPlainText())))
        scroll.setWidget(panel); content.addWidget(scroll,1)
        layout.addWidget(button('Ausgewählten Kurzprompt kopieren',self.copy_selected)); self.search_timer=QTimer(self); self.search_timer.setSingleShot(True); self.search_timer.timeout.connect(self.render)
        self.query.textChanged.connect(lambda: self.search_timer.start(100)); self.tree.itemDoubleClicked.connect(self.insert_prompt); self.data=[]; self.reload()
    def stop_tasks(self):
        self.search_timer.stop(); self.tree.fit_timer.stop(); self.tree.header()._timer.stop()
    def reload(self):
        try: self.data=directory.load(); self.render()
        except Exception as exc: error(self,exc)
    def render(self):
        self.search_timer.stop()
        opened={self.tree.topLevelItem(i).text(0) for i in range(self.tree.topLevelItemCount()) if self.tree.topLevelItem(i).isExpanded()}
        query=self.query.text(); count=0; icon=vector_icon('folder')
        self.tree.setUpdatesEnabled(False)
        try:
            self.tree.clear()
            roots=[]
            for name,entries in directory.search(self.data,query):
                root=QTreeWidgetItem([name,f'{len(entries)} Prompts']); root.setIcon(0,icon); count+=len(entries)
                root.addChildren([QTreeWidgetItem([entry['prompt'],entry['description']]) for entry in entries]); roots.append(root)
            self.tree.addTopLevelItems(roots)
            for root in roots: root.setExpanded(bool(query) or root.text(0) in opened)
        finally: self.tree.setUpdatesEnabled(True)
        self.status.setText(f'{count} Treffer | {sum(len(g["prompts"]) for g in self.data)} Prompts | {len(self.data)} Kategorien')
    def copy_item(self,item):
        if item and item.parent(): copy(item.text(0)); self.status.setText('Kurzprompt kopiert.')
    def copy_selected(self):
        self.copy_item(self.tree.currentItem())
    def insert_prompt(self,item,column=0):
        if not item or not item.parent(): return
        from PySide6.QtGui import QTextCursor
        cursor=self.generator.textCursor(); cursor.movePosition(QTextCursor.MoveOperation.End)
        # Inspect only the preceding character, not the whole growing generator.
        previous=QTextCursor(cursor)
        if previous.movePosition(QTextCursor.MoveOperation.PreviousCharacter,QTextCursor.MoveMode.KeepAnchor) and not previous.selectedText().isspace(): cursor.insertText(' ')
        cursor.insertText(item.text(0)); self.generator.setTextCursor(cursor); self.generator.ensureCursorVisible()
        self.status.setText('Kurzprompt in den Promptgenerator eingefügt.')
    def commit(self,payload):
        try: self.data=directory.commit(payload); self.render()
        except Exception as exc: error(self,exc)
    def add(self):
        dialog=QDialog(self); dialog.setWindowTitle('Prompt hinzufügen'); layout=QVBoxLayout(dialog); categories=QComboBox(); categories.addItems([g['name'] for g in self.data]); categories.addItem('+ Neue Kategorie',True); name=QLineEdit(); name.setPlaceholderText('Neue Kategorie'); prompt=QLineEdit(); prompt.setPlaceholderText('/Kurzprompt'); description=QPlainTextEdit(); description.setPlaceholderText('Beschreibung'); name.setVisible(categories.currentData() is True); categories.currentIndexChanged.connect(lambda _:name.setVisible(categories.currentData() is True))
        for w in (categories,name,prompt,description): layout.addWidget(w)
        bar(layout,button('Speichern',dialog.accept),button('Abbrechen',dialog.reject))
        if dialog.exec():
            new=categories.currentData() is True; self.commit(dict(action='add',category=name.text() if new else categories.currentText(),newCategory=new,prompt=prompt.text(),description=description.toPlainText()))
    def remove(self):
        item=self.tree.currentItem()
        if not item: return
        payload=dict(action='deletePrompt',category=item.parent().text(0),prompt=item.text(0)) if item.parent() else dict(action='deleteCategory',category=item.text(0))
        if QMessageBox.question(self,'Löschen',f'{item.text(0)} endgültig löschen?')==QMessageBox.StandardButton.Yes: self.commit(payload)
