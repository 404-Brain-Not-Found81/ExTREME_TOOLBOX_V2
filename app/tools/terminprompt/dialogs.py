"""Native date, time and reminder pickers with the original input rules."""
import re
from datetime import date, datetime
from PySide6.QtCore import QDate, QLocale, Qt
from PySide6.QtWidgets import (QCalendarWidget, QComboBox, QDialog, QFormLayout,
    QHBoxLayout, QLabel, QMessageBox, QSpinBox, QVBoxLayout)
from app.ui.widgets.metal_button import MetalButton
from .backend import DATE_FORMAT, normalize_date, normalize_time


def action(label, icon, callback):
    button = MetalButton(label, icon)
    button.setProperty('imageAction', True)
    button.setMinimumHeight(44)
    button.clicked.connect(callback)
    return button


class Picker(QDialog):
    def __init__(self, parent, title):
        super().__init__(parent)
        self.setObjectName('settingsDialog')
        self.setWindowTitle(title)
        self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(12, 12, 12, 12)
        self.value = None

    def choose(self, value):
        self.value = value
        self.accept()

    def buttons(self, *buttons):
        row = QHBoxLayout()
        for label, icon, callback in buttons:
            row.addWidget(action(label, icon, callback))
        self.root.addLayout(row)


class CalendarDialog(Picker):
    def __init__(self, parent, initial):
        super().__init__(parent, 'Datum auswählen')
        try:
            selected = datetime.strptime(normalize_date(initial), DATE_FORMAT).date()
        except ValueError:
            selected = date.today()
        self.calendar = QCalendarWidget()
        self.calendar.setLocale(QLocale(QLocale.Language.German, QLocale.Country.Austria))
        self.calendar.setFirstDayOfWeek(Qt.DayOfWeek.Monday)
        self.calendar.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        self.calendar.setDateRange(QDate(1, 1, 1), QDate(9999, 12, 31))
        self.calendar.setSelectedDate(QDate(selected.year, selected.month, selected.day))
        self.calendar.setStyleSheet('''QCalendarWidget QToolButton, QCalendarWidget QSpinBox {background:#2A0101;color:#f1e7e7;border:1px solid #754343;} QCalendarWidget QAbstractItemView {background:#171111;color:#e5e0e0;selection-background-color:#752020;selection-color:white;} QCalendarWidget QMenu {background:#171111;color:#e5e0e0;}''')
        self.root.addWidget(self.calendar)
        self.calendar.clicked.connect(lambda value: self.choose(value.toString('dd.MM.yyyy')))
        self.calendar.activated.connect(lambda value: self.choose(value.toString('dd.MM.yyyy')))
        self.buttons(('HEUTE', 'calendar', lambda: self.choose(date.today().strftime(DATE_FORMAT))),
                     ('ÜBERNEHMEN', 'check', lambda: self.choose(self.calendar.selectedDate().toString('dd.MM.yyyy'))),
                     ('ABBRECHEN', 'close', self.reject))


class TimeDialog(Picker):
    def __init__(self, parent, initial):
        super().__init__(parent, 'Uhrzeit auswählen')
        try:
            hour, minute = map(int, normalize_time(initial).split(':'))
        except ValueError:
            now = datetime.now(); hour, minute = now.hour, now.minute
        self.hour = QSpinBox(); self.hour.setRange(0, 23); self.hour.setValue(hour)
        self.minute = QSpinBox(); self.minute.setRange(0, 59); self.minute.setValue(minute)
        form = QFormLayout(); form.addRow('Stunde', self.hour); form.addRow('Minute', self.minute)
        self.root.addLayout(form)
        self.buttons(('ÜBERNEHMEN','check',self.confirm), ('ABBRECHEN','close',self.reject))

    def confirm(self):
        if not self.hour.hasAcceptableInput() or not self.minute.hasAcceptableInput():
            QMessageBox.warning(self, 'Ungültige Uhrzeit', 'Bitte eine gültige Stunde und Minute auswählen.')
            return
        self.choose(normalize_time(f'{self.hour.value():02d}:{self.minute.value():02d}'))


UNITS = ('Minuten', 'Stunden', 'Tage', 'Wochen')
SINGULAR = dict(zip(UNITS, ('Minute', 'Stunde', 'Tag', 'Woche')))


def parse_reminder(value):
    match = re.fullmatch(r'\s*(\d+)\s+(Minute|Minuten|Stunde|Stunden|Tag|Tage|Woche|Wochen)\s+vorher\s*', value)
    if match:
        unit = next(unit for unit in UNITS if match[2] in (unit, SINGULAR[unit]))
        return match[1], unit
    return '30', 'Minuten'


def format_reminder(amount, unit):
    if not 1 <= amount <= 999:
        raise ValueError('Bitte eine Zahl von 1 bis 999 eingeben.')
    unit = unit if unit in UNITS else 'Minuten'
    return f'{amount} {SINGULAR[unit] if amount == 1 else unit} vorher'


class ReminderDialog(Picker):
    def __init__(self, parent, initial):
        super().__init__(parent, 'Erinnerung auswählen')
        amount, unit = parse_reminder(initial)
        # Editable, as in the original; reject rather than silently clamp bad values.
        from PySide6.QtWidgets import QLineEdit
        self.amount = QLineEdit(amount)
        self.unit = QComboBox(); self.unit.addItems(UNITS); self.unit.setCurrentText(unit)
        self.root.addWidget(QLabel('Zeitspanne vor dem Termin'))
        form = QFormLayout(); form.addRow('Anzahl (1–999)', self.amount); form.addRow('Einheit', self.unit)
        self.root.addLayout(form)
        self.buttons(('ÜBERNEHMEN','check',self.confirm), ('LEEREN','close',lambda: self.choose('')), ('ABBRECHEN','close',self.reject))

    def confirm(self):
        try:
            value = format_reminder(int(self.amount.text()), self.unit.currentText())
        except ValueError:
            QMessageBox.warning(self,'Ungültige Erinnerung','Bitte eine Zahl von 1 bis 999 eingeben.')
            return
        self.choose(value)
