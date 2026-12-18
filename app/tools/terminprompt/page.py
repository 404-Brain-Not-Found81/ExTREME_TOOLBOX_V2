"""Embedded TerminTool page. No web server, worker or additional library is needed."""
from datetime import date, datetime
from PySide6.QtCore import Qt, QSignalBlocker
from PySide6.QtWidgets import (QAbstractItemView, QBoxLayout, QComboBox, QDialog,
    QGridLayout, QGroupBox, QHeaderView, QLabel, QLineEdit, QMessageBox,
    QPlainTextEdit, QScrollArea, QSizePolicy, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget)
from app.ui.buttons.terminprompt import add, update, clear, delete, delete_all, save, calendar, time, reminder
from .backend import (Appointment, DATE_FORMAT, TIME_FORMAT, DEFAULT_DURATION_MINUTES,
    DEFAULT_EMOJI, DURATION_PRESETS, MAX_APPOINTMENTS, MAX_REMINDERS,
    load_appointments, output_path, save_appointments, validate_appointment)
from .dialogs import CalendarDialog, TimeDialog, ReminderDialog

REMINDER_PRESETS = ('', '5 Minuten vorher', '10 Minuten vorher', '15 Minuten vorher',
    '30 Minuten vorher', '1 Stunde vorher', '2 Stunden vorher', '1 Tag vorher',
    '2 Tage vorher', '1 Woche vorher')


class TerminPromptPage(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName('homeBody')
        self.appointments = []
        self.selected_index = None
        self.setStyleSheet('''QLineEdit,QPlainTextEdit,QSpinBox {background:#171111;color:#f1e7e7;border:1px solid #754343;padding:5px;selection-background-color:#752020;} QLineEdit:focus,QPlainTextEdit:focus,QSpinBox:focus {border:1px solid #ee8888;} QTableWidget {alternate-background-color:#211111;}''')
        outer = QVBoxLayout(self); outer.setContentsMargins(10,10,10,10)
        title = QLabel('TERMINPROMPT'); title.setStyleSheet('font-size:18px;font-weight:bold;'); outer.addWidget(title)
        intro = QLabel('Maximal 100 Termine · bis zu 5 Erinnerungen je Termin · Termine.txt auf dem Desktop'); intro.setWordWrap(True); outer.addWidget(intro)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setMinimumWidth(0); outer.addWidget(scroll,1)
        body = QWidget(); body.setObjectName('homeBody'); scroll.setWidget(body)
        self.split = QBoxLayout(QBoxLayout.Direction.TopToBottom,body); self.split.setContentsMargins(0,0,0,0); self.split.setSpacing(8)
        form = self.build_form(); listing = self.build_list()
        self.split.addWidget(form,1); self.split.addWidget(listing,2)
        self.status = QLabel('Bereit.'); self.status.setWordWrap(True); outer.addWidget(self.status)
        self.path_label = QLabel(); self.path_label.setWordWrap(True); self.path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse); outer.addWidget(self.path_label)
        self.clear_form(); self.load_existing()

    def build_form(self):
        group = QGroupBox('TERMIN ERFASSEN'); group.setMinimumWidth(0)
        root = QVBoxLayout(group); root.setSpacing(7)
        grid = QGridLayout(); grid.setColumnStretch(1,1); root.addLayout(grid)
        self.emoji = QLineEdit(); self.emoji.setPlaceholderText(f'leer = {DEFAULT_EMOJI}')
        self.title = QLineEdit()
        self.date = QLineEdit(); self.date.setPlaceholderText('TT.MM.JJJJ')
        self.time = QLineEdit(); self.time.setPlaceholderText('HH:MM')
        self.duration = QComboBox(); self.duration.setEditable(True); self.duration.addItems(DURATION_PRESETS)
        for row,(label,widget) in enumerate((('Emoji (optional)',self.emoji),('Termintitel *',self.title),('Datum *',self.date),('Uhrzeit *',self.time),('Termindauer (Min.) *',self.duration))):
            grid.addWidget(QLabel(label),row,0); grid.addWidget(widget,row,1,1,2 if row in (0,1,4) else 1)
        grid.addWidget(calendar.create_button(self),2,2); grid.addWidget(time.create_button(self),3,2)
        note = QLabel('Standard: 5 Minuten. Eigene ganzzahlige Dauer von 1 bis 10080 Minuten.'); note.setWordWrap(True); root.addWidget(note)
        note = QLabel('ERINNERUNGEN (OPTIONAL)\nOhne Eintrag: 30 Minuten vorher (automatisch).'); note.setWordWrap(True); root.addWidget(note)
        reminders = QGridLayout(); reminders.setColumnStretch(1,1); root.addLayout(reminders)
        self.reminders = []
        for i in range(MAX_REMINDERS):
            combo = QComboBox(); combo.setEditable(True); combo.addItems(REMINDER_PRESETS); combo.setMinimumWidth(0); combo.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
            self.reminders.append(combo); reminders.addWidget(QLabel(f'Erinnerung {i+1}'),i,0); reminders.addWidget(combo,i,1); reminders.addWidget(reminder.create_button(self,i),i,2)
        root.addWidget(QLabel('Terminbeschreibung'))
        self.description = QPlainTextEdit(); self.description.setMinimumHeight(100); root.addWidget(self.description,1)
        # Stack actions on narrow screens, without clipping any label.
        for module in (add,update,clear): root.addWidget(module.create_button(self))
        return group

    def build_list(self):
        group = QGroupBox('TERMINÜBERSICHT'); group.setMinimumWidth(0)
        root = QVBoxLayout(group); self.count = QLabel(); root.addWidget(self.count)
        self.table = QTableWidget(0,5); self.table.setHorizontalHeaderLabels(['Datum','Zeit','Dauer','Titel','Erinnerungen'])
        self.table.setMinimumWidth(0); self.table.setMinimumHeight(230)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSortingEnabled(False); self.table.setAlternatingRowColors(True); self.table.setWordWrap(True)
        self.table.verticalHeader().hide(); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        for col,width in enumerate((95,65,90,200,112)): self.table.setColumnWidth(col,width)
        self.table.horizontalHeader().setSectionResizeMode(3,QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setMinimumSectionSize(50)
        self.table.itemSelectionChanged.connect(self.on_selection)
        root.addWidget(self.table,1)
        for module in (delete,delete_all,save): root.addWidget(module.create_button(self))
        return group

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'split'):
            direction = QBoxLayout.Direction.LeftToRight if self.width() >= 1050 else QBoxLayout.Direction.TopToBottom
            if self.split.direction() != direction: self.split.setDirection(direction)

    def pick(self,dialog,setter):
        try:
            if dialog.exec() == QDialog.DialogCode.Accepted and dialog.value is not None: setter(dialog.value)
        finally:
            dialog.deleteLater()

    def open_calendar(self): self.pick(CalendarDialog(self,self.date.text()),self.date.setText)
    def open_time(self): self.pick(TimeDialog(self,self.time.text()),self.time.setText)
    def open_reminder(self,i):
        field = self.reminders[i]; self.pick(ReminderDialog(self,field.currentText()),field.setEditText)

    def from_form(self):
        return validate_appointment(Appointment(emoji=self.emoji.text(),title=self.title.text(),date_text=self.date.text(),time_text=self.time.text(),duration_minutes=self.duration.currentText(),reminders=[x.currentText() for x in self.reminders],description=self.description.toPlainText()))

    def validated_form(self):
        try: return self.from_form()
        except ValueError as exc: QMessageBox.warning(self,'Eingabe prüfen',str(exc)); return None

    def selected(self):
        if self.selected_index is None or not 0 <= self.selected_index < len(self.appointments):
            QMessageBox.information(self,'Keine Auswahl','Bitte zuerst einen Termin in der Liste auswählen.'); return None
        return self.selected_index

    def confirm(self,title,text):
        from .dialogs import Picker
        dialog=Picker(self,title); note=QLabel(text); note.setWordWrap(True); dialog.root.addWidget(note)
        dialog.buttons(('ABBRECHEN','close',dialog.reject),('JA, LÖSCHEN','trash',dialog.accept))
        try: return dialog.exec()==QDialog.DialogCode.Accepted
        finally: dialog.deleteLater()

    def add_appointment(self):
        if len(self.appointments)>=MAX_APPOINTMENTS:
            QMessageBox.warning(self,'Limit erreicht',f'Es können maximal {MAX_APPOINTMENTS} Termine angelegt werden.'); return
        appointment=self.validated_form()
        if appointment is None: return
        self.appointments.append(appointment); row=len(self.appointments)-1; self.table.insertRow(row); self.write_row(row,appointment)
        self.update_count(); self.clear_form(keep_date_time=True)
        self.status.setText(f'Termin hinzugefügt. {len(self.appointments)} / {MAX_APPOINTMENTS} Termine vorhanden.')

    def update_selected(self):
        row=self.selected()
        if row is None: return
        appointment=self.validated_form()
        if appointment is None: return
        self.appointments[row]=appointment; self.write_row(row,appointment); self.status.setText('Ausgewählter Termin wurde aktualisiert.')

    def delete_selected(self):
        row=self.selected()
        if row is None or not self.confirm('Termin löschen',f'„{self.appointments[row].full_title}“ wirklich löschen?'): return
        with QSignalBlocker(self.table):
            del self.appointments[row]; self.table.removeRow(row)
        self.update_count(); self.clear_form(keep_date_time=True); self.status.setText('Termin gelöscht.')

    def delete_all(self):
        if not self.appointments or not self.confirm('Alle löschen','Wirklich alle Termine aus der aktuellen Liste löschen?'): return
        self.appointments.clear()
        with QSignalBlocker(self.table): self.table.setRowCount(0)
        self.update_count(); self.clear_form(keep_date_time=True); self.status.setText('Alle Termine aus der Liste wurden gelöscht. Datei noch nicht gespeichert.')

    def clear_form(self,keep_date_time=False):
        self.emoji.clear(); self.title.clear()
        if not keep_date_time: self.date.setText(date.today().strftime(DATE_FORMAT)); self.time.setText(datetime.now().strftime(TIME_FORMAT))
        self.duration.setEditText(str(DEFAULT_DURATION_MINUTES))
        for combo in self.reminders: combo.setEditText('')
        self.description.clear(); self.selected_index=None; self.table.clearSelection(); self.table.setCurrentCell(-1,-1)

    def on_selection(self):
        rows=self.table.selectedItems()
        if not rows: self.selected_index=None; return
        row=rows[0].row()
        if not 0<=row<len(self.appointments): return
        self.selected_index=row; a=self.appointments[row]
        self.emoji.setText(a.emoji); self.title.setText(a.title); self.date.setText(a.date_text); self.time.setText(a.time_text); self.duration.setEditText(str(a.duration_minutes))
        for i,combo in enumerate(self.reminders): combo.setEditText(a.reminders[i] if i<len(a.reminders) else '')
        self.description.setPlainText(a.description); self.status.setText(f'Termin {row+1} ausgewählt.')

    @staticmethod
    def row_values(a):
        return (a.date_text,a.time_text,f'{a.duration_minutes} Min.',a.full_title,str(len(a.reminders)) if a.reminders else '1 (auto)')

    def write_row(self,row,a):
        for col,value in enumerate(self.row_values(a)):
            item=QTableWidgetItem(value); item.setToolTip(value)
            if col!=3: item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row,col,item)
        self.table.resizeRowToContents(row)

    def update_count(self): self.count.setText(f'{len(self.appointments)} / {MAX_APPOINTMENTS} Termine')

    def load_existing(self):
        try:
            self.path_label.setText(str(output_path())); self.appointments=load_appointments()
        except (OSError,UnicodeError) as exc:
            self.path_label.setText('Desktop / Termine.txt'); self.status.setText(f'Vorhandene Termine.txt konnte nicht gelesen werden: {exc}')
        self.table.setUpdatesEnabled(False)
        try:
            with QSignalBlocker(self.table):
                self.table.setRowCount(len(self.appointments))
                for i,a in enumerate(self.appointments): self.write_row(i,a)
        finally: self.table.setUpdatesEnabled(True)
        self.update_count()
        if self.appointments: self.status.setText(f'{len(self.appointments)} vorhandene Termine aus Termine.txt geladen.')

    def save(self):
        try: path=save_appointments(self.appointments)
        except (OSError,ValueError) as exc: QMessageBox.critical(self,'Speichern fehlgeschlagen',f'Termine.txt konnte nicht gespeichert werden:\n{exc}'); return
        self.path_label.setText(str(path)); self.status.setText(f'Gespeichert: {path.name} ({len(self.appointments)} Termine)')
        QMessageBox.information(self,'Gespeichert',f'{len(self.appointments)} Termine wurden in\n{path}\ngespeichert.')

    def stop_tasks(self):
        # This native page starts no background task. Like the original, save is explicit.
        pass
