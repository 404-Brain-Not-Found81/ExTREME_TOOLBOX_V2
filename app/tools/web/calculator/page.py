from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QTextEdit, QButtonGroup, QScrollArea, QSizePolicy, QGridLayout, QLayout, QMessageBox
from PySide6.QtCore import QSignalBlocker, Qt, QTimer, QEvent, Signal, QStandardPaths, QSaveFile, QIODevice
from PySide6.QtGui import QTextOption, QFontMetricsF
from app.ui.widgets.metal_button import MetalButton
from math import ceil
from pathlib import Path
from ..widgets import NativePage, label, button, bar, copy, status_label
from .logic import (FORMATS, FORMAT_NAMES, parse, format_number, convert_input,
                    calculate, format_result, display_result, csv_payload)


class NumberEdit(QTextEdit):
    """Grow with the visual lines; the outer calculator scroll area owns scrolling."""
    activated = Signal(object)

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.activated.emit(self)

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        # Also report clicks when the editor already owns keyboard focus.
        self.activated.emit(self)

    def __init__(self):
        super().__init__()
        self.setAcceptRichText(False)
        self.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
        self.setWordWrapMode(QTextOption.WrapMode.WrapAnywhere)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.setMinimumWidth(0)
        self.setStyleSheet('QTextEdit { background: #171111; color: #f1e7e7; border: 1px solid #754343; padding: 5px; selection-background-color: #752020; } QTextEdit:focus { border-color: #ef6666; } QTextEdit[readOnly="true"] { background: #100909; color: #f1d0d0; }')
        self.ensurePolished()
        self.setFixedHeight(self._single_line_height() + 12)  # initial border and padding
        self.height_timer=QTimer(self); self.height_timer.setSingleShot(True)
        self.height_timer.timeout.connect(self._resize_document)
        self.document().documentLayout().documentSizeChanged.connect(lambda *_: self.height_timer.start(0))

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'height_timer') and event.size().width()!=event.oldSize().width(): self.height_timer.start(0)

    def showEvent(self,event):
        super().showEvent(event)
        self.height_timer.start(0)

    def changeEvent(self, event):
        super().changeEvent(event)
        if hasattr(self, 'height_timer') and event.type() in (QEvent.Type.FontChange, QEvent.Type.StyleChange):
            self.height_timer.start(0)

    def _single_line_height(self):
        doc = self.document()
        return ceil(QFontMetricsF(doc.defaultFont()).lineSpacing() + 2 * doc.documentMargin())

    def _resize_document(self):
        # Qt reports the actual wrapped document height, including document margins.
        # The viewport difference adds the current style's frame and padding once.
        size = self.document().documentLayout().documentSize()
        chrome = max(0, self.height() - self.viewport().height())
        height = min(16777215, max(self._single_line_height(), ceil(size.height())) + chrome + 1)
        if height != self.height():
            self.setFixedHeight(height)


class CalculatorPage(NativePage):
    def __init__(self):
        super().__init__(); self.steps = []; self.active_input = None; self.default_format = "dec"
        layout = QVBoxLayout(self)
        download = MetalButton('DOWNLOAD', 'download')
        download.setMinimumWidth(download.fontMetrics().horizontalAdvance('DOWNLOAD') + 48)
        download.clicked.connect(self.download_csv)
        self.heading(layout, "RECHNER", "Präzise Ganzzahlberechnungen · verkettete Rechenschritte", "calculator", action=download)
        self.count = status_label(); layout.addWidget(self.count)
        self.recalc_timer = QTimer(self); self.recalc_timer.setSingleShot(True)
        self.recalc_timer.timeout.connect(self.recalculate)
        content = QHBoxLayout(); layout.addLayout(content,1)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setMinimumWidth(0)
        scroll.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        content.addWidget(scroll,3)
        actions = QWidget(); actions.setObjectName('nativeHeader'); actions.setMinimumWidth(0)
        actions.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        col = QVBoxLayout(actions); col.setContentsMargins(5,8,5,8)
        col.addWidget(label('ZAHLENFELD'))
        keypad = QGridLayout(); keypad.setSpacing(4)
        for column in range(3):
            keypad.setColumnStretch(column, 1)
        self.digit_keys = {}
        for position, digit in enumerate('7894561230'):
            key = MetalButton(digit, '')
            self.digit_keys[digit] = key
            key.setProperty('textOnly', True)
            key.setProperty('imageAction', True)
            key.setMinimumWidth(0)
            key.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            key.setFixedHeight(36)
            # Keep the editor's focus and cursor/selection when a digit is clicked.
            key.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            key.setToolTip(f'{digit} an der Cursorposition einfügen')
            key.clicked.connect(lambda checked=False, value=digit: self.insert_digit(value))
            if digit == '0':
                keypad.addWidget(key, 3, 0, 1, 3)
            else:
                keypad.addWidget(key, position // 3, position % 3)
        col.addLayout(keypad)
        for title, icon, callback in [('+ RECHENSCHRITT','calculator',self.add),('NEU BERECHNEN','calculator',self.recalculate),('ALLES LÖSCHEN','trash',self.clear)]:
            control = MetalButton(title,icon); control.setProperty('imageAction',True); control.setProperty('responsiveAction',True)
            control.setMinimumHeight(76); control.setMinimumWidth(0)
            control.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
            control.clicked.connect(lambda checked=False, cb=callback: cb()); col.addWidget(control)
        self.format_status = label('EINGABEFORMAT')
        col.addWidget(self.format_status)
        self.global_formats = QButtonGroup(actions)
        self.global_formats.setExclusive(True)
        for mode in FORMATS:
            title = 'HEX ANSICHT' if mode == 'hex' else FORMAT_NAMES[mode]
            control = self.format_button(title, mode, sidebar=True)
            self.global_formats.addButton(control)
            col.addWidget(control)
        self.global_formats.buttonClicked.connect(lambda choice: self.change_format(choice.property('numberFormat')))
        col.addStretch()
        action_scroll = QScrollArea(); action_scroll.setWidgetResizable(True); action_scroll.setMinimumWidth(0)
        action_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        action_scroll.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        action_scroll.setWidget(actions); content.addWidget(action_scroll,1)
        body = QWidget(); self.body = QVBoxLayout(body)
        self.body.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        self.body.addStretch(); scroll.setWidget(body)
        self.add()

    def activate_input(self, field):
        # A click/focus on an output or chained read-only field disarms the keypad.
        self.active_input = field if not field.isReadOnly() else None
        self.update_keypad()

    def insert_digit(self, digit):
        field = self.active_input
        if field is None or field.isReadOnly() or not field.isVisibleTo(self):
            return
        if not self.digit_keys[digit].isEnabled():
            return
        # Remember the editor's live selection before restoring focus. Qt's
        # QTextCursor handles selection replacement and insertion in one edit.
        cursor = field.textCursor()
        field.setFocus(Qt.FocusReason.OtherFocusReason)
        cursor.insertText(digit)
        field.setTextCursor(cursor)
        field.ensureCursorVisible()

    def add(self):
        box = QGroupBox(); layout = QVBoxLayout(box)
        box.setProperty('numberFormat', self.default_format)
        a, b, out = (NumberEdit() for _ in range(3))
        out.setReadOnly(True)
        box.input_a_label = label(); box.input_b_label = label(); box.output_label = label()
        layout.addWidget(box.input_a_label); layout.addWidget(a)
        layout.addWidget(label('Berechnungsart / Zahlenformat'))
        op = QButtonGroup(box); op.setExclusive(True)
        choices = []
        for title, key in [('Addition','add'),('Subtraktion','sub'),('Multiplikation','mul'),('Division','div')]:
            choice = MetalButton(title, key)
            choice.setProperty('choice', True)
            choice.setProperty('operator', key)
            choice.setCheckable(True)
            choice.setMinimumHeight(44)
            choice.setProperty('shortChoice', True)
            choice.setMinimumWidth(choice.fontMetrics().horizontalAdvance(title)+48)
            op.addButton(choice); choices.append(choice)
        choices[0].setChecked(True)
        box.formats = QButtonGroup(box); box.formats.setExclusive(True)
        for mode in FORMATS:
            choice = self.format_button(FORMAT_NAMES[mode], mode)
            box.formats.addButton(choice); choices.append(choice)
        box.formats.buttonClicked.connect(lambda choice: self.change_format(choice.property('numberFormat'), box))
        bar(layout, *choices)
        layout.addWidget(box.input_b_label); layout.addWidget(b)
        status = status_label(); layout.addWidget(box.output_label); layout.addWidget(out); layout.addWidget(status)
        step = (box,a,b,op,out,status); self.steps.append(step)
        bar(layout,button('Ergebnis kopieren',lambda: self.copy_result(out)),button('Entfernen',lambda: self.remove(step)))
        self.body.insertWidget(self.body.count()-1,box)
        for field in (a,b,out): field.activated.connect(self.activate_input)
        a.textChanged.connect(self.schedule_calculation); b.textChanged.connect(self.schedule_calculation)
        op.buttonToggled.connect(lambda _button, checked: self.recalculate() if checked else None)
        self.sync_formats()
        self.recalculate()
        if len(self.steps) == 1:
            self.activate_input(a)
            a.setFocus(Qt.FocusReason.OtherFocusReason)

    def copy_result(self, out):
        if self.recalc_timer.isActive(): self.recalculate()
        copy(out.toPlainText())

    def remove(self, step):
        if any(self.active_input is field for field in (step[1],step[2],step[4])):
            self.active_input = None
        self.steps.remove(step); self.body.removeWidget(step[0]); step[0].hide(); step[0].deleteLater(); self.sync_formats(); self.recalculate()

    def clear(self):
        self.active_input = None
        for step in self.steps: self.body.removeWidget(step[0]); step[0].hide(); step[0].deleteLater()
        self.steps.clear(); self.default_format = "dec"; self.add()

    def schedule_calculation(self):
        self.recalc_timer.start(100)

    def stop_tasks(self):
        self.active_input = None
        self.recalc_timer.stop()
        for _,a,b,_,out,_ in self.steps:
            for field in (a,b,out): field.height_timer.stop()

    @staticmethod
    def format_button(title, mode, sidebar=False):
        control = MetalButton(title, mode)
        control.setProperty('choice', True)
        control.setProperty('numberFormat', mode)
        control.setProperty('metalAccent', '#871700')
        control.setCheckable(True)
        if sidebar:
            control.setProperty('imageAction', True)
            control.setProperty('responsiveAction', True)
            control.setMinimumHeight(60)
            control.setMinimumWidth(0)
            control.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            control.setToolTip(f'{FORMAT_NAMES[mode]} für alle Rechenschritte (Eingabe und Ausgabe)')
        else:
            control.setProperty('shortChoice', True)
            control.setMinimumHeight(44)
            control.setMinimumWidth(control.fontMetrics().horizontalAdvance(title)+48)
            control.setToolTip(f'{FORMAT_NAMES[mode]} für diesen Rechenschritt (Eingabe und Ausgabe)')
        return control

    @staticmethod
    def select_format(group, mode):
        # The global group has no selected button if individual steps differ.
        group.setExclusive(False)
        for choice in group.buttons():
            choice.setChecked(choice.property('numberFormat') == mode)
        group.setExclusive(True)

    def sync_formats(self):
        modes = set()
        for box, a, b, _, out, _ in self.steps:
            mode = box.property('numberFormat'); modes.add(mode)
            self.select_format(box.formats, mode)
            name = FORMAT_NAMES[mode]
            box.input_a_label.setText(f'Zwischenwert / Eingabe A · {name}')
            box.input_b_label.setText(f'Eingabe B · {name}')
            box.output_label.setText(f'Ergebnis · {name}')
            for field in (a, b):
                field.setPlaceholderText({'dec': 'z. B. 255', 'hex': 'z. B. FF', 'bin': 'z. B. 11111111', 'base64': 'z. B. /w=='}[mode])
        uniform = next(iter(modes)) if len(modes) == 1 else self.default_format if not modes else None
        if uniform is not None:
            self.default_format = uniform
        self.select_format(self.global_formats, uniform)
        self.format_status.setText('EINGABEFORMAT · ' + (FORMAT_NAMES[uniform] if uniform else 'GEMISCHT'))
        self.update_keypad()

    def update_keypad(self):
        mode = next((box.property('numberFormat') for box,a,b,_,_,_ in self.steps
                     if self.active_input is a or self.active_input is b), self.default_format)
        for digit, key in self.digit_keys.items():
            key.setEnabled(mode != 'bin' or digit in '01')

    def change_format(self, target, selected_box=None):
        affected = [step for step in self.steps if selected_box is None or step[0] is selected_box]
        # Convert only editable source values. All chained values are regenerated.
        # Stage changes before committing so invalid text cannot be reinterpreted.
        changes = []
        try:
            for box,a,b,_,_,_ in affected:
                source = box.property('numberFormat')
                if source == target:
                    continue
                fields = (a,b) if not a.isReadOnly() else (b,)
                for field in fields:
                    changes.append((field, convert_input(field.toPlainText(), source, target)))
        except ValueError as exc:
            self.sync_formats()
            QMessageBox.warning(self, 'Formatwechsel nicht möglich', f'{exc} Eingabe korrigieren oder löschen.')
            return
        for field, text in changes:
            if field.toPlainText() != text:
                with QSignalBlocker(field): field.setPlainText(text)
        changed = any(box.property('numberFormat') != target for box, *_ in affected)
        for box, *_ in affected:
            box.setProperty('numberFormat', target)
        if selected_box is None:
            self.default_format = target
        self.sync_formats()
        if changed:
            self.recalculate()

    def recalculate(self, *, export=False):
        self.recalc_timer.stop()
        current = None
        previous_mode = None
        current_display = ""
        rows = [] if export else None
        invalid = False
        self.count.setText(f'Rechenschritte: {len(self.steps)}')
        for i,(box,a,b,op,out,status) in enumerate(self.steps):
            box.setTitle(f'RECHENSCHRITT {i+1}')
            mode = box.property('numberFormat')
            if a.isReadOnly() != (i>0): a.setReadOnly(i>0)
            if a.isReadOnly() and self.active_input is a: self.active_input = None
            if i:
                value = '' if current is None else (current_display if previous_mode == mode else format_number(current, mode))
                if a.toPlainText() != value:
                    with QSignalBlocker(a): a.setPlainText(value)
            try:
                left = parse(a.toPlainText(), mode) if i==0 else current
                if left is None: raise ValueError('Vorheriger Rechenschritt ungültig.')
                right = parse(b.toPlainText(), mode)
                operator = op.checkedButton().property('operator')
                result = calculate(operator, left, right)
                formatted = format_result(result, mode)
                text = display_result(formatted)
                current = result[0]
                current_display, previous_mode = formatted[0], mode
                if out.toPlainText() != text: out.setPlainText(text)
                status.setText('OK: berechnet.')
                if export:
                    rows.append((i+1, mode, value if i else format_number(left, mode), operator,
                                 format_number(right, mode), formatted))
            except ValueError as exc:
                current = None; current_display = ""; invalid = True
                if not out.document().isEmpty(): out.clear()
                status.setText(f'FEHLER: {exc}')
        self.update_keypad()
        if export:
            if invalid or not rows:
                raise ValueError('CSV-Export benötigt mindestens einen vollständig gültigen Rechenschritt. Bitte alle Eingaben prüfen.')
            return csv_payload(rows)

    def download_csv(self):
        try:
            payload = self.recalculate(export=True)
            desktop = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DesktopLocation)
            if not desktop or not Path(desktop).is_dir():
                raise OSError('Der Desktop-Ordner ist nicht verfügbar.')
            path = Path(desktop) / 'calculator.csv'
            file = QSaveFile(str(path))
            if not file.open(QIODevice.OpenModeFlag.WriteOnly):
                raise OSError(file.errorString())
            if file.write(payload) != len(payload):
                file.cancelWriting()
                raise OSError(file.errorString())
            if not file.commit():
                raise OSError(file.errorString())
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, 'CSV-Export fehlgeschlagen', str(exc))
            return
        QMessageBox.information(self, 'CSV-Export', f'Gespeichert: {path}')
